"""Gera versão adicional da Tampa Superior planificada com V-groove para impressão plana.

Mantém as tampas originais intactas e adiciona `tampa_superior_plana_vgroove.stl`
(e arquivo .blend dedicado) para as duas versões baseadas no CAGE+v2.stl:
  - 01_original_mesma_espessura_4_partes (espessura central 6,0 mm, dobradiça 0,65 mm)
  - 02_reforcada_mais_grossa_4_partes    (espessura central 8,2 mm, dobradiça 0,75 mm)

Ângulos medidos diretamente na malha original (tampa_superior.stl):
  - Aba esquerda (-X): 20,9° em relação à horizontal (eixo de dobra em X = -37,5 mm)
  - Aba direita  (+X): 21,7° em relação à horizontal (eixo de dobra em X = +35,5 mm)

Ao dobrar as abas para cima após a impressão, as faces do V-groove se fecham
exatamente nos ângulos de 20,9° e 21,7°, travando na geometria original para colagem.

Execução:
  /usr/local/bin/blender -b --python /Users/luizcarlospereira/programas/blender/gaiola_v2/base_original_dividida/scripts/gerar_tampa_vgroove.py
"""

import json
import math
import os
import struct
import bmesh
import bpy
from mathutils import Matrix, Vector

DIRETORIO_SCRIPTS = os.path.dirname(os.path.abspath(__file__))
DIRETORIO_SAIDA = os.path.dirname(DIRETORIO_SCRIPTS)
PASTA_BLEND = os.path.join(DIRETORIO_SAIDA, "modelos_blend")
PASTA_STL = os.path.join(DIRETORIO_SAIDA, "stls")
PASTA_RENDERS = os.path.join(DIRETORIO_SAIDA, "renders")
CAMINHO_RELATORIO = os.path.join(DIRETORIO_SAIDA, "relatorio_tampa_vgroove.json")

# Parâmetros medidos exatamente no CAGE+v2.stl (tampa_superior.stl)
ANGULO_ESQ_GRAUS = 20.9
ANGULO_DIR_GRAUS = 21.7
X_DOBRA_ESQ = -37.5
X_DOBRA_DIR = 35.5

CONFIGS_TAMPA_VGROOVE = [
    {
        "versao_pasta": "01_original_mesma_espessura_4_partes",
        "nome_blend": "01_tampa_plana_vgroove_original.blend",
        "espessura_dobradica": 0.65,
        "altura_corte_v": 20.0,
    },
    {
        "versao_pasta": "02_reforcada_mais_grossa_4_partes",
        "nome_blend": "02_tampa_plana_vgroove_reforcada.blend",
        "espessura_dobradica": 0.75,
        "altura_corte_v": 22.0,
    },
]


def configurar_cena_mm():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    cena = bpy.context.scene
    cena.unit_settings.system = "METRIC"
    cena.unit_settings.scale_length = 0.001
    cena.unit_settings.length_unit = "MILLIMETERS"
    return cena


def criar_material_pbr(nome, cor_rgba, metalico=0.55, rugosidade=0.38):
    mat = bpy.data.materials.new(name=nome)
    mat.use_nodes = True
    principled = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    principled.inputs["Base Color"].default_value = cor_rgba
    principled.inputs["Metallic"].default_value = metalico
    principled.inputs["Roughness"].default_value = rugosidade
    mat.diffuse_color = cor_rgba
    return mat


def remover_objeto(objeto):
    malha = objeto.data if objeto.type == "MESH" else None
    bpy.data.objects.remove(objeto, do_unlink=True)
    if malha is not None and malha.users == 0:
        bpy.data.meshes.remove(malha)


def duplicar_objeto(objeto, nome):
    copia = objeto.copy()
    copia.data = objeto.data.copy()
    copia.name = nome
    bpy.context.scene.collection.objects.link(copia)
    return copia


def contar_nao_manifold(objeto):
    bm = bmesh.new()
    bm.from_mesh(objeto.data)
    ruins = sum(1 for a in bm.edges if (not a.is_manifold) or a.is_boundary)
    bm.free()
    return ruins


def validar_malha(objeto):
    bm = bmesh.new()
    bm.from_mesh(objeto.data)
    bm.edges.ensure_lookup_table()
    nm = sum(1 for a in bm.edges if not a.is_manifold)
    ab = sum(1 for a in bm.edges if a.is_boundary)
    vs = sum(1 for v in bm.verts if len(v.link_edges) == 0)
    vol = abs(bm.calc_volume()) / 1000.0
    tris = sum(max(1, len(f.verts) - 2) for f in bm.faces)
    bm.free()
    coords = [objeto.matrix_world @ Vector(c) for c in objeto.bound_box]
    dims = [round(max(v[i] for v in coords) - min(v[i] for v in coords), 2) for i in range(3)]
    return {
        "nome": objeto.name,
        "estanque": (nm == 0 and ab == 0 and vs == 0),
        "arestas_nao_manifold": nm,
        "arestas_abertas": ab,
        "vertices_soltos": vs,
        "triangulos": tris,
        "volume_cm3": round(vol, 2),
        "dimensoes_mm": dims,
    }


def aplicar_booleano(alvo, ferramenta, operacao="DIFFERENCE"):
    backup = alvo.data.copy()
    bpy.context.view_layer.update()
    mod = alvo.modifiers.new(name="Bool_Manifold", type="BOOLEAN")
    mod.operation = operacao
    mod.solver = "MANIFOLD"
    mod.object = ferramenta
    bpy.ops.object.select_all(action="DESELECT")
    alvo.select_set(True)
    bpy.context.view_layer.objects.active = alvo
    bpy.ops.object.modifier_apply(modifier=mod.name)

    if contar_nao_manifold(alvo) > 0:
        ruim = alvo.data
        alvo.data = backup
        if ruim.users == 0:
            bpy.data.meshes.remove(ruim)
        mod = alvo.modifiers.new(name="Bool_Exact", type="BOOLEAN")
        mod.operation = operacao
        mod.solver = "EXACT"
        mod.object = ferramenta
        bpy.ops.object.modifier_apply(modifier=mod.name)
    else:
        if backup.users == 0:
            bpy.data.meshes.remove(backup)

    remover_objeto(ferramenta)


def criar_caixa(nome, x_min, x_max, y_min, y_max, z_min, z_max):
    bm = bmesh.new()
    v = [
        bm.verts.new((x_min, y_min, z_min)),
        bm.verts.new((x_max, y_min, z_min)),
        bm.verts.new((x_max, y_max, z_min)),
        bm.verts.new((x_min, y_max, z_min)),
        bm.verts.new((x_min, y_min, z_max)),
        bm.verts.new((x_max, y_min, z_max)),
        bm.verts.new((x_max, y_max, z_max)),
        bm.verts.new((x_min, y_max, z_max)),
    ]
    bm.faces.new([v[0], v[3], v[2], v[1]])
    bm.faces.new([v[4], v[5], v[6], v[7]])
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new([v[i], v[j], v[j + 4], v[i + 4]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    malha = bpy.data.meshes.new(nome)
    bm.to_mesh(malha)
    bm.free()
    obj = bpy.data.objects.new(nome, malha)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def criar_prisma_v_groove(nome, x_vertice, z_vertice, angulo_total_graus, altura_z, y_min=-45.0, y_max=45.0):
    """Cria cunha triangular em V com vértice em (x_vertice, z_vertice) e ângulo total exato."""
    meio_ang = math.radians(angulo_total_graus / 2.0)
    meia_abertura = altura_z * math.tan(meio_ang)
    bm = bmesh.new()
    # Perfil triangular no plano XZ extrudado ao longo de Y
    pts_xz = [
        (x_vertice, z_vertice),
        (x_vertice + meia_abertura, z_vertice + altura_z),
        (x_vertice - meia_abertura, z_vertice + altura_z),
    ]
    v_tras = [bm.verts.new((x, y_min, z)) for x, z in pts_xz]
    v_frente = [bm.verts.new((x, y_max, z)) for x, z in pts_xz]
    bm.faces.new(v_tras)
    bm.faces.new(list(reversed(v_frente)))
    for i in range(3):
        j = (i + 1) % 3
        bm.faces.new([v_tras[i], v_frente[i], v_frente[j], v_tras[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    malha = bpy.data.meshes.new(nome)
    bm.to_mesh(malha)
    bm.free()
    obj = bpy.data.objects.new(nome, malha)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def rotacionar_em_torno_eixo_y(objeto, x_pivo, z_pivo, angulo_graus):
    """Rotaciona os vértices do objeto em torno da reta (X=x_pivo, Z=z_pivo) paralela a Y."""
    rad = math.radians(angulo_graus)
    pivo = Vector((x_pivo, 0.0, z_pivo))
    rot = Matrix.Rotation(rad, 4, "Y")
    mat = Matrix.Translation(pivo) @ rot @ Matrix.Translation(-pivo)
    bm = bmesh.new()
    bm.from_mesh(objeto.data)
    bmesh.ops.transform(bm, matrix=mat, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(objeto.data)
    bm.free()
    objeto.data.update()


def exportar_stl_mm(objeto, caminho):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    objeto.select_set(True)
    bpy.context.view_layer.objects.active = objeto
    bpy.ops.wm.stl_export(
        filepath=caminho,
        export_selected_objects=True,
        apply_modifiers=True,
        use_scene_unit=False,
    )
    with open(caminho, "rb") as arq:
        arq.seek(80)
        n_tri = struct.unpack("<I", arq.read(4))[0]
        mn = [1e12] * 3
        mx = [-1e12] * 3
        for _ in range(n_tri):
            d = struct.unpack("<12fH", arq.read(50))
            for v in range(3):
                for e in range(3):
                    val = d[3 + v * 3 + e]
                    if val < mn[e]:
                        mn[e] = val
                    if val > mx[e]:
                        mx[e] = val
    return {
        "triangulos": n_tri,
        "dimensoes_mm": [round(mx[i] - mn[i], 2) for i in range(3)],
        "tamanho_kb": round(os.path.getsize(caminho) / 1024.0, 1),
    }


def gerar_uma_tampa_vgroove(cfg):
    pasta_v = cfg["versao_pasta"]
    print(f"\n=== Gerando tampa plana V-groove: {pasta_v} ===")
    cena = configurar_cena_mm()

    stl_entrada = os.path.join(PASTA_STL, pasta_v, "tampa_superior.stl")
    bpy.ops.wm.stl_import(filepath=stl_entrada)
    orig = bpy.context.active_object
    orig.name = "Tampa_Original_Temp"

    # Recorta a tampa em 3 trechos com leve sobreposição para planificação e união sem folgas
    centro = duplicar_objeto(orig, "Tampa_Plana_VGroove")
    aplicar_booleano(centro, criar_caixa("Masc_Centro", X_DOBRA_ESQ - 0.5, X_DOBRA_DIR + 0.5, -150.0, 150.0, -20.0, 60.0), "INTERSECT")

    aba_esq = duplicar_objeto(orig, "Aba_Esq_Temp")
    aplicar_booleano(aba_esq, criar_caixa("Masc_Esq", -120.0, X_DOBRA_ESQ + 0.8, -150.0, 150.0, -20.0, 60.0), "INTERSECT")
    # Planifica aba esquerda em torno do pivô (X_DOBRA_ESQ, Z=0) — regra da mão direita em Y: negativo abaixa -X para Z=0
    rotacionar_em_torno_eixo_y(aba_esq, X_DOBRA_ESQ, 0.0, -ANGULO_ESQ_GRAUS)

    aba_dir = duplicar_objeto(orig, "Aba_Dir_Temp")
    aplicar_booleano(aba_dir, criar_caixa("Masc_Dir", X_DOBRA_DIR - 0.8, 120.0, -150.0, 150.0, -20.0, 60.0), "INTERSECT")
    # Planifica aba direita em torno do pivô (X_DOBRA_DIR, Z=0) — regra da mão direita em Y: positivo abaixa +X para Z=0
    rotacionar_em_torno_eixo_y(aba_dir, X_DOBRA_DIR, 0.0, ANGULO_DIR_GRAUS)

    remover_objeto(orig)

    # Garante que todas as faces inferiores planas fiquem alinhadas exatamente em Z >= 0.0
    for obj_parte in [centro, aba_esq, aba_dir]:
        bm = bmesh.new()
        bm.from_mesh(obj_parte.data)
        z_min = min(v.co.z for v in bm.verts)
        if abs(z_min) > 1e-4:
            bmesh.ops.translate(bm, verts=bm.verts, vec=Vector((0.0, 0.0, -z_min)))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(obj_parte.data)
        bm.free()
        obj_parte.data.update()

    print("  [DEBUG] centro:", validar_malha(centro)["volume_cm3"], "esq:", validar_malha(aba_esq)["volume_cm3"], "dir:", validar_malha(aba_dir)["volume_cm3"])
    # Une as 3 partes em uma peça única contínua
    aplicar_booleano(centro, aba_esq, "UNION")
    print("  [DEBUG] pos union esq:", validar_malha(centro)["volume_cm3"])
    aplicar_booleano(centro, aba_dir, "UNION")
    print("  [DEBUG] pos union dir:", validar_malha(centro)["volume_cm3"])

    # Corta os dois V-grooves exatos nas linhas de dobra deixando a dobradiça viva na base (Z=0..esp_dobradica)
    esp_dob = cfg["espessura_dobradica"]
    alt_v = cfg["altura_corte_v"]
    v_esq = criar_prisma_v_groove("Corte_V_Esq", X_DOBRA_ESQ, esp_dob, ANGULO_ESQ_GRAUS, alt_v, y_min=-150.0, y_max=150.0)
    v_dir = criar_prisma_v_groove("Corte_V_Dir", X_DOBRA_DIR, esp_dob, ANGULO_DIR_GRAUS, alt_v, y_min=-150.0, y_max=150.0)
    aplicar_booleano(centro, v_esq, "DIFFERENCE")
    aplicar_booleano(centro, v_dir, "DIFFERENCE")

    # Apoia o conjunto final exatamente em Z = 0
    bm = bmesh.new()
    bm.from_mesh(centro.data)
    z_min_final = min(v.co.z for v in bm.verts)
    bmesh.ops.translate(bm, verts=bm.verts, vec=Vector((0.0, 0.0, -z_min_final)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(centro.data)
    bm.free()
    centro.data.update()

    mat = criar_material_pbr("Material_Tampa_VGroove", (0.15, 0.18, 0.22, 1.0))
    centro.data.materials.clear()
    centro.data.materials.append(mat)

    info = validar_malha(centro)
    print(
        f"  [MALHA] {info['nome']}: estanque={info['estanque']} | "
        f"nm={info['arestas_nao_manifold']} | ab={info['arestas_abertas']} | "
        f"vol={info['volume_cm3']} cm³ | dims={info['dimensoes_mm']} mm"
    )
    if not info["estanque"]:
        raise RuntimeError(f"Malha não estanque em {pasta_v}: {info}")

    caminho_stl = os.path.join(PASTA_STL, pasta_v, "tampa_superior_plana_vgroove.stl")
    stl_info = exportar_stl_mm(centro, caminho_stl)

    caminho_blend = os.path.join(PASTA_BLEND, cfg["nome_blend"])
    bpy.ops.wm.save_as_mainfile(filepath=caminho_blend)

    return {
        "versao": pasta_v,
        "angulo_v_esquerdo_graus": ANGULO_ESQ_GRAUS,
        "angulo_v_direito_graus": ANGULO_DIR_GRAUS,
        "espessura_dobradica_mm": esp_dob,
        "arquivo_blend": f"base_original_dividida/modelos_blend/{cfg['nome_blend']}",
        "arquivo_stl": f"base_original_dividida/stls/{pasta_v}/tampa_superior_plana_vgroove.stl",
        "malha": info,
        "stl": stl_info,
    }


def renderizar_tampa(caminho_blend, nome_png, pos_cam, alvo, lente=45.0):
    bpy.ops.wm.open_mainfile(filepath=caminho_blend)
    cena = bpy.context.scene
    cena.render.engine = "CYCLES"
    cena.cycles.device = "CPU"
    cena.cycles.samples = 24
    cena.cycles.use_denoising = False
    cena.render.resolution_x = 800
    cena.render.resolution_y = 600
    cena.render.image_settings.file_format = "PNG"

    mundo = bpy.data.worlds.new("Mundo_Estudio")
    cena.world = mundo
    mundo.use_nodes = True
    fundo = next(n for n in mundo.node_tree.nodes if n.type == "BACKGROUND")
    fundo.inputs["Color"].default_value = (0.78, 0.80, 0.84, 1.0)
    fundo.inputs["Strength"].default_value = 0.88

    alvo_v = Vector(alvo)
    for ln, pos, energia in [
        ("L1", (180.0, -200.0, 220.0), 360000.0),
        ("L2", (-180.0, 180.0, 180.0), 240000.0),
    ]:
        ld = bpy.data.lights.new(ln, "AREA")
        ld.energy = energia
        ld.size = 160.0
        lo = bpy.data.objects.new(ln, ld)
        lo.location = Vector(pos)
        lo.rotation_euler = (alvo_v - lo.location).to_track_quat("-Z", "Y").to_euler()
        cena.collection.objects.link(lo)

    cd = bpy.data.cameras.new("Cam")
    cd.lens = lente
    cd.clip_start = 1.0
    cd.clip_end = 5000.0
    co = bpy.data.objects.new("Cam", cd)
    co.location = Vector(pos_cam)
    co.rotation_euler = (alvo_v - co.location).to_track_quat("-Z", "Y").to_euler()
    cena.collection.objects.link(co)
    cena.camera = co

    caminho_png = os.path.join(PASTA_RENDERS, nome_png)
    cena.render.filepath = caminho_png
    bpy.ops.render.render(write_still=True)
    print(f"[RENDER] {caminho_png}")


def main():
    os.makedirs(PASTA_BLEND, exist_ok=True)
    os.makedirs(PASTA_RENDERS, exist_ok=True)
    resultados = [gerar_uma_tampa_vgroove(cfg) for cfg in CONFIGS_TAMPA_VGROOVE]

    with open(CAMINHO_RELATORIO, "w", encoding="utf-8") as arq:
        json.dump({"tampas_vgroove": resultados}, arq, indent=2, ensure_ascii=False)
    print(f"[OK] Relatório salvo: {CAMINHO_RELATORIO}")

    b1 = os.path.join(PASTA_BLEND, "01_tampa_plana_vgroove_original.blend")
    b2 = os.path.join(PASTA_BLEND, "02_tampa_plana_vgroove_reforcada.blend")

    renderizar_tampa(b1, "13_tampa_vgroove_original_plana.png", (0.0, -140.0, 155.0), (0.0, 54.0, 4.0), lente=42.0)
    renderizar_tampa(b2, "14_tampa_vgroove_reforcada_closeup.png", (-40.0, -55.0, 68.0), (-36.0, 54.0, 4.0), lente=55.0)
    print("[CONCLUÍDO] Tampas V-groove e renders gerados com sucesso!")


if __name__ == "__main__":
    main()
