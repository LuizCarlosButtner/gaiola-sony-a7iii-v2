"""Gera tampas superiores planificadas com V-groove limpo e base 100% reta na mesa.

Parte SEMPRE da malha uniforme `01_original_mesma_espessura_4_partes/tampa_superior.stl`
(6,00 mm de espessura uniforme, sem rampa/degrau), corta pelos planos bissetores exatos
dos dois vincos (zero sobreposição), planifica as duas abas em Z = 0, preenche os vincos
com pontes limpas, aplica reforço uniforme opcional (8,20 mm sem deformar o cold shoe) e
corta os dois sulcos em V com os ângulos exatos medidos (20,9° esquerdo e 21,7° direito).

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

STL_ORIGEM_UNIFORME = os.path.join(
    PASTA_STL, "01_original_mesma_espessura_4_partes", "tampa_superior.stl"
)

# Parâmetros exatos dos vincos medidos em ORIG_01
ANGULO_ESQ_GRAUS = 20.9
ANGULO_DIR_GRAUS = 21.7
X_DOBRA_ESQ = -40.00
X_DOBRA_DIR = 37.60
ESPESSURA_ORIGINAL_MM = 6.00
ESPESSURA_REFORCADA_MM = 8.20


def configurar_cena_mm():
    """Reinicia a cena em milímetros (1 BU = 1 mm)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    cena = bpy.context.scene
    cena.unit_settings.system = "METRIC"
    cena.unit_settings.scale_length = 0.001
    cena.unit_settings.length_unit = "MILLIMETERS"
    return cena


def criar_material_pbr(nome, cor_rgba, metalico=0.55, rugosidade=0.38):
    """Cria material PBR buscando Principled BSDF pelo tipo."""
    mat = bpy.data.materials.new(name=nome)
    mat.use_nodes = True
    principled = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    principled.inputs["Base Color"].default_value = cor_rgba
    principled.inputs["Metallic"].default_value = metalico
    principled.inputs["Roughness"].default_value = rugosidade
    mat.diffuse_color = cor_rgba
    return mat


def remover_objeto(objeto):
    """Remove objeto e sua malha órfã."""
    malha = objeto.data if objeto.type == "MESH" else None
    bpy.data.objects.remove(objeto, do_unlink=True)
    if malha is not None and malha.users == 0:
        bpy.data.meshes.remove(malha)


def duplicar_objeto(objeto, nome):
    """Duplica objeto e malha na cena ativa."""
    copia = objeto.copy()
    copia.data = objeto.data.copy()
    copia.name = nome
    bpy.context.scene.collection.objects.link(copia)
    return copia


def contar_nao_manifold(objeto):
    """Conta arestas não-manifold e abertas."""
    bm = bmesh.new()
    bm.from_mesh(objeto.data)
    ruins = sum(1 for a in bm.edges if (not a.is_manifold) or a.is_boundary)
    bm.free()
    return ruins


def validar_malha(objeto):
    """Retorna métricas de estanqueidade, volume e dimensões."""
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


def validar_planicidade_base(objeto):
    """Verifica que toda a face de apoio na mesa (entre as pontas) está rente a Z=0 sem rampa."""
    bm = bmesh.new()
    bm.from_mesh(objeto.data)
    faixas_irregulares = []
    # Ignora a extremidade extrema do encaixe vertical (< -66 e > +66) e verifica de -64 a +64
    for x in range(-64, 65, 4):
        zs = [v.co.z for v in bm.verts if abs(v.co.x - x) <= 2.0]
        if zs and min(zs) > 0.15:
            faixas_irregulares.append((x, round(min(zs), 2)))
    bm.free()
    return faixas_irregulares


def aplicar_booleano(alvo, ferramenta, operacao="DIFFERENCE"):
    """Executa booleano MANIFOLD com fallback automático para EXACT."""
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
    """Cria paralelepípedo fechado."""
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


def _criar_prisma_xz(nome, pontos_xz, y_min=-150.0, y_max=150.0):
    """Extruda um polígono 2D no plano XZ ao longo de Y."""
    area = 0.0
    for i in range(len(pontos_xz)):
        x1, z1 = pontos_xz[i]
        x2, z2 = pontos_xz[(i + 1) % len(pontos_xz)]
        area += x1 * z2 - x2 * z1
    pts = list(reversed(pontos_xz)) if area < 0.0 else list(pontos_xz)

    bm = bmesh.new()
    v_tras = [bm.verts.new((x, y_min, z)) for x, z in pts]
    v_frente = [bm.verts.new((x, y_max, z)) for x, z in pts]
    bm.faces.new(v_tras)
    bm.faces.new(list(reversed(v_frente)))
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([v_tras[i], v_frente[i], v_frente[j], v_tras[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    malha = bpy.data.meshes.new(nome)
    bm.to_mesh(malha)
    bm.free()
    obj = bpy.data.objects.new(nome, malha)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def criar_prisma_v_groove(nome, x_vertice, z_vertice, angulo_total_graus, altura_z):
    """Cria cunha triangular em V limpa para subtração booleana."""
    meio_ang = math.radians(angulo_total_graus / 2.0)
    meia_abertura = altura_z * math.tan(meio_ang)
    pts_xz = [
        (x_vertice, z_vertice),
        (x_vertice + meia_abertura, z_vertice + altura_z),
        (x_vertice - meia_abertura, z_vertice + altura_z),
    ]
    return _criar_prisma_xz(nome, pts_xz, y_min=-150.0, y_max=150.0)


def rotacionar_em_torno_eixo_y(objeto, x_pivo, z_pivo, angulo_graus):
    """Rotaciona vértices em torno da linha (X=x_pivo, Z=z_pivo) paralela a Y."""
    rad = math.radians(angulo_graus)
    pivo = Vector((x_pivo, 0.0, z_pivo))
    mat = Matrix.Translation(pivo) @ Matrix.Rotation(rad, 4, "Y") @ Matrix.Translation(-pivo)
    bm = bmesh.new()
    bm.from_mesh(objeto.data)
    bmesh.ops.transform(bm, matrix=mat, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(objeto.data)
    bm.free()
    objeto.data.update()


# Furos de acessórios maiores que M5 (1/4"-20) medidos nos eixos exatos da tampa planificada para converter em M5
FUROS_CONVERTER_M5 = [
    (11.65, 69.25, 7.8),  # Centro da ponte frontal (era 1/4"-20: Ø5,11–6,35 mm)
    (54.28, 54.08, 8.0),  # Centro da aba direita (era 1/4"-20: Ø5,11–6,35 mm)
]
DIAMETRO_FURO_M5 = 4.55


def _criar_cilindro_z(nome, cx, cy, diametro, z_min, z_max, segmentos=36):
    """Cria cilindro vertical fechado paralelo ao eixo Z."""
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segmentos,
        radius1=diametro / 2.0,
        radius2=diametro / 2.0,
        depth=(z_max - z_min),
    )
    bmesh.ops.translate(bm, verts=bm.verts, vec=Vector((cx, cy, (z_min + z_max) / 2.0)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    malha = bpy.data.meshes.new(nome)
    bm.to_mesh(malha)
    bm.free()
    obj = bpy.data.objects.new(nome, malha)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _alinhar_face_inferior_zero(objeto, x_min, x_max):
    """Translada o trecho em Z para que sua face plana inferior encoste exatamente em Z = 0."""
    bm = bmesh.new()
    bm.from_mesh(objeto.data)
    zs = [v.co.z for v in bm.verts if x_min <= v.co.x <= x_max]
    if zs:
        desloc_z = -min(zs)
        if abs(desloc_z) > 1e-4:
            bmesh.ops.translate(bm, verts=bm.verts, vec=Vector((0.0, 0.0, desloc_z)))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.to_mesh(objeto.data)
    bm.free()
    objeto.data.update()


def construir_tampa_plana_vgroove(esp_dobradica_mm, reforcar_para_8_2mm=True, nome_objeto="Tampa_Plana_VGroove"):
    """Constrói tampa plana com V-groove limpo, zero fragmentos e base reta em Z=0."""
    bpy.ops.wm.stl_import(filepath=STL_ORIGEM_UNIFORME)
    orig = bpy.context.active_object
    orig.name = "Tampa_Orig_Uniforme_Temp"

    # Planos bissetores exatos (zero sobreposição entre os 3 trechos!)
    z_inf_corte = -20.0
    z_sup_corte = 50.0
    tan_b_esq = math.tan(math.radians(ANGULO_ESQ_GRAUS / 2.0))
    tan_b_dir = math.tan(math.radians(ANGULO_DIR_GRAUS / 2.0))

    x_be_inf = X_DOBRA_ESQ + z_inf_corte * tan_b_esq
    x_be_sup = X_DOBRA_ESQ + z_sup_corte * tan_b_esq
    x_bd_inf = X_DOBRA_DIR - z_inf_corte * tan_b_dir
    x_bd_sup = X_DOBRA_DIR - z_sup_corte * tan_b_dir

    # 1. Centro (entre os dois bissetores)
    centro = duplicar_objeto(orig, nome_objeto)
    masc_centro = _criar_prisma_xz(
        "Masc_Centro_Bissetor",
        [(x_be_inf, z_inf_corte), (x_bd_inf, z_inf_corte), (x_bd_sup, z_sup_corte), (x_be_sup, z_sup_corte)],
    )
    aplicar_booleano(centro, masc_centro, "INTERSECT")

    # 2. Aba esquerda (à esquerda do bissetor esquerdo) -> planifica girando -20.9° e apoia em Z=0
    aba_esq = duplicar_objeto(orig, "Aba_Esq_Temp")
    masc_esq = _criar_prisma_xz(
        "Masc_Esq_Bissetor",
        [(-120.0, z_inf_corte), (x_be_inf, z_inf_corte), (x_be_sup, z_sup_corte), (-120.0, z_sup_corte)],
    )
    aplicar_booleano(aba_esq, masc_esq, "INTERSECT")
    rotacionar_em_torno_eixo_y(aba_esq, X_DOBRA_ESQ, 0.0, -ANGULO_ESQ_GRAUS)
    _alinhar_face_inferior_zero(aba_esq, -65.0, -44.0)

    # 3. Aba direita (à direita do bissetor direito) -> planifica girando +21.7° e apoia em Z=0
    aba_dir = duplicar_objeto(orig, "Aba_Dir_Temp")
    masc_dir = _criar_prisma_xz(
        "Masc_Dir_Bissetor",
        [(x_bd_inf, z_inf_corte), (120.0, z_inf_corte), (120.0, z_sup_corte), (x_bd_sup, z_sup_corte)],
    )
    aplicar_booleano(aba_dir, masc_dir, "INTERSECT")
    rotacionar_em_torno_eixo_y(aba_dir, X_DOBRA_DIR, 0.0, ANGULO_DIR_GRAUS)
    _alinhar_face_inferior_zero(aba_dir, 42.0, 65.0)

    remover_objeto(orig)

    # 4. Pontes sólidas limpas preenchendo os dois vincos de ponta a ponta (zero fresta!)
    ponte_esq = criar_caixa("Ponte_Vinco_Esq", X_DOBRA_ESQ - 3.0, X_DOBRA_ESQ + 3.0, 30.3, 52.1, 0.0, ESPESSURA_ORIGINAL_MM)
    ponte_dir = criar_caixa("Ponte_Vinco_Dir", X_DOBRA_DIR - 3.0, X_DOBRA_DIR + 3.0, 24.2, 64.6, 0.0, ESPESSURA_ORIGINAL_MM)

    aplicar_booleano(centro, aba_esq, "UNION")
    aplicar_booleano(centro, aba_dir, "UNION")
    aplicar_booleano(centro, ponte_esq, "UNION")
    aplicar_booleano(centro, ponte_dir, "UNION")

    # 5. Reforço uniforme opcional (6,00 -> 8,20 mm) SEM criar rampa embaixo, SEM alterar o cold shoe
    # e SEM alongar os furos M3 das pontas laterais (na ponta direita X > 69 os furos M3 começam em Z = 3,73 mm)
    z_topo_atual = ESPESSURA_ORIGINAL_MM
    if reforcar_para_8_2mm:
        delta_esp = ESPESSURA_REFORCADA_MM - ESPESSURA_ORIGINAL_MM  # +2.20 mm
        bm = bmesh.new()
        bm.from_mesh(centro.data)
        for v in bm.verts:
            limiar_z = 2.8 if v.co.x > 69.0 else 4.8
            if v.co.z >= limiar_z:
                v.co.z += delta_esp
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(centro.data)
        bm.free()
        centro.data.update()
        z_topo_atual = ESPESSURA_REFORCADA_MM

    # 6. Converte os 2 furos maiores (1/4"-20) para o mesmo padrão M5 (Ø4,55 mm) dos demais 12 furos
    for idx, (fx, fy, diam_tampao) in enumerate(FUROS_CONVERTER_M5):
        tampao = _criar_cilindro_z(f"Tampao_Furo_{idx}", fx, fy, diam_tampao, 0.0, z_topo_atual)
        aplicar_booleano(centro, tampao, "UNION")
        furo_m5 = _criar_cilindro_z(f"Furo_M5_Conv_{idx}", fx, fy, DIAMETRO_FURO_M5, -1.5, z_topo_atual + 1.5)
        aplicar_booleano(centro, furo_m5, "DIFFERENCE")

    # 7. Garante base inferior 100% plana em Z = 0.00 (remove qualquer micro-saliência < 0)
    corte_piso = criar_caixa("Corte_Nivelamento_Mesa", -150.0, 150.0, -150.0, 150.0, -20.0, 0.0)
    aplicar_booleano(centro, corte_piso, "DIFFERENCE")

    # 8. Corta os dois V-grooves limpos na altura exata da dobradiça
    v_esq = criar_prisma_v_groove("Corte_V_Esq", X_DOBRA_ESQ, esp_dobradica_mm, ANGULO_ESQ_GRAUS, 25.0)
    v_dir = criar_prisma_v_groove("Corte_V_Dir", X_DOBRA_DIR, esp_dobradica_mm, ANGULO_DIR_GRAUS, 25.0)
    aplicar_booleano(centro, v_esq, "DIFFERENCE")
    aplicar_booleano(centro, v_dir, "DIFFERENCE")

    return centro


def exportar_stl_mm(objeto, caminho):
    """Exporta STL binário em escala 1:1 (mm) e lê as dimensões reais do arquivo."""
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


def gerar_uma_tampa_padrao(versao_pasta, nome_blend, esp_dobradica_mm, reforcar):
    """Gera, valida (estanqueidade + planicidade), salva .blend e exporta STL."""
    print(f"\n=== Gerando tampa plana V-groove: {versao_pasta} ===")
    configurar_cena_mm()
    tampa = construir_tampa_plana_vgroove(
        esp_dobradica_mm=esp_dobradica_mm,
        reforcar_para_8_2mm=reforcar,
        nome_objeto="Tampa_Plana_VGroove",
    )
    mat = criar_material_pbr("Material_Tampa_VGroove", (0.15, 0.18, 0.22, 1.0))
    tampa.data.materials.clear()
    tampa.data.materials.append(mat)

    info = validar_malha(tampa)
    irreg = validar_planicidade_base(tampa)
    print(
        f"  [MALHA] estanque={info['estanque']} | nm={info['arestas_nao_manifold']} | "
        f"ab={info['arestas_abertas']} | vol={info['volume_cm3']} cm³ | dims={info['dimensoes_mm']} | degraus={irreg}"
    )
    if not info["estanque"] or irreg:
        raise RuntimeError(f"Falha de validação em {versao_pasta}: info={info}, degraus={irreg}")

    caminho_stl = os.path.join(PASTA_STL, versao_pasta, "tampa_superior_plana_vgroove.stl")
    stl_info = exportar_stl_mm(tampa, caminho_stl)
    os.makedirs(PASTA_BLEND, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(PASTA_BLEND, nome_blend))

    return {
        "versao": versao_pasta,
        "angulo_v_esquerdo_graus": ANGULO_ESQ_GRAUS,
        "angulo_v_direito_graus": ANGULO_DIR_GRAUS,
        "espessura_dobradica_mm": esp_dobradica_mm,
        "reforcada_8_2mm": reforcar,
        "arquivo_blend": f"base_original_dividida/modelos_blend/{nome_blend}",
        "arquivo_stl": f"base_original_dividida/stls/{versao_pasta}/tampa_superior_plana_vgroove.stl",
        "malha": info,
        "stl": stl_info,
    }


def main():
    resultados = [
        gerar_uma_tampa_padrao("01_original_mesma_espessura_4_partes", "01_tampa_plana_vgroove_original.blend", 1.20, False),
        gerar_uma_tampa_padrao("02_reforcada_mais_grossa_4_partes", "02_tampa_plana_vgroove_reforcada.blend", 1.64, True),
    ]
    with open(CAMINHO_RELATORIO, "w", encoding="utf-8") as arq:
        json.dump({"tampas_vgroove": resultados}, arq, indent=2, ensure_ascii=False)
    print(f"\n[OK] Relatório salvo: {CAMINHO_RELATORIO}")


if __name__ == "__main__":
    main()
