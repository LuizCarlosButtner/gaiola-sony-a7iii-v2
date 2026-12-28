"""Gera versões avançadas a partir do CAGE+v2.stl (sem chanfro Z) + peça de teste M4.

Entregas geradas em base_original_dividida/:
  1. 03_reforcada_topo_avancado_frente_4_partes:
     - Base original reforçada SEM chanfro no eixo Z (desce reta 90° até a mesa -> zero warp em PETG).
     - Colunas originais reforçadas (8,5 mm) com furos piloto M4 bem apertados (Ø3,4 mm).
     - Novo topo avançado para a frente (-Y), livrando totalmente botões, dial, EVF e hot shoe.
  2. 04_reforcada_colunas_altas_topo_reto_rosca_m4:
     - Mesma base reta sem chanfro Z.
     - Colunas mais altas e retas até Z = +42,2 mm (vão interno 90,2 mm para A7 III e A7 IV).
     - Tampa superior 100% RETA e plana (8,0 mm), avançada para frente (-Y), com 4 parafusos M4 verticais
       em rosca direta apertada (Ø3,4 mm) + espigas de alinhamento.
  3. 05_reforcada_colunas_altas_topo_reto_porca_m4:
     - Igual à versão 04, mas com alojamentos laterais para 8 porcas sextavadas M4 DIN 934
       (4 embaixo + 4 em cima) em flanges locais discretos de 10,0 mm nas pontas das colunas.
  4. teste_rosca_m4_5_furos:
     - Bloco vertical de calibração (82 × 18 × 16 mm, sem chanfro Z) com 5 furos de rosca direta M4
       do mais largo ao mais apertado (3.8, 3.6, 3.5, 3.4 e 3.2 mm) e marcação legível no topo.

Execução:
  /usr/local/bin/blender -b --python /Users/luizcarlospereira/programas/blender/gaiola_v2/base_original_dividida/scripts/gerar_versoes_avancadas.py
"""

import json
import math
import os
import struct
import bmesh
import bpy
from mathutils import Matrix, Vector

CAMINHO_STL_ORIGINAL = (
    "/Users/luizcarlospereira/programas/nao_programas/3D/05_Audio_Video_e_Cameras/"
    "Camera_Cage_and_Cable_Clamps/CAGE+v2.stl"
)

DIRETORIO_SCRIPTS = os.path.dirname(os.path.abspath(__file__))
DIRETORIO_SAIDA = os.path.dirname(DIRETORIO_SCRIPTS)
PASTA_BLEND = os.path.join(DIRETORIO_SAIDA, "modelos_blend")
PASTA_STL = os.path.join(DIRETORIO_SAIDA, "stls")
PASTA_RENDERS = os.path.join(DIRETORIO_SAIDA, "renders")
CAMINHO_RELATORIO = os.path.join(DIRETORIO_SAIDA, "relatorio_versoes_avancadas.json")

# Medidas verificadas no CAGE+v2.stl
X_ORIG_ESQ_EXT = -71.0
X_ORIG_ESQ_INT = -65.0
X_ORIG_DIR_INT = 66.0
X_ORIG_DIR_EXT = 72.0
Z_ORIG_BASE_INF = -54.3
Z_ORIG_TOPO_SUP = 48.0

# Reforço padrão (8,5 mm nas colunas, 8,5 mm base reta, 8,0 mm tampa)
REFORCO_X = 2.5
REFORCO_Z_BASE = 2.2
X_ESQ_EXT = X_ORIG_ESQ_EXT - REFORCO_X  # -73.5
X_ESQ_INT = X_ORIG_ESQ_INT              # -65.0
X_ESQ_MEIO = (X_ESQ_EXT + X_ESQ_INT) / 2.0  # -69.25

X_DIR_INT = X_ORIG_DIR_INT              # +66.0
X_DIR_EXT = X_ORIG_DIR_EXT + REFORCO_X  # +74.5
X_DIR_MEIO = (X_DIR_INT + X_DIR_EXT) / 2.0  # +70.25

Z_BASE_INF = Z_ORIG_BASE_INF - REFORCO_Z_BASE  # -56.5
Z_CORTE_CANOA = -50.2  # Acima do chanfro inferior original ("canoa")
Z_CORTE_INF = -46.5
Z_CORTE_SUP_BASE = 27.0
Z_CORTE_SUP_TOPO = 32.0
Z_PARAFUSO_SUP_MEIA = 29.5

# Altura do topo reto e avançado para frente (cobre com folga A7 III 95,6 mm e A7 IV 96,4 mm)
Z_TAMPA_RETA_INF = 42.2  # Vão interno sobre piso da base (-48,0) = 90,2 mm (ombros A7 III/IV ~82 mm)
Z_TAMPA_RETA_SUP = 50.2  # Espessura da laje superior = 8,0 mm

# Centro exato da rosca 1/4"-20 medido no CAGE+v2.stl
X_TRIPE_ORIG = 13.10
Y_TRIPE_ORIG = 2.34

# Parâmetros M4 apertado (calibrável após o teste de 5 furos!)
DIAMETRO_PILOTO_M4_APERTADO = 3.4
DIAMETRO_PASSANTE_M4 = 4.3
DIAMETRO_ESCAREADO_M4 = 7.2
PROFUNDIDADE_ESCAREADO_M4 = 4.0
LARGURA_PORCA_M4 = 7.3
ALTURA_PORCA_M4 = 3.6
FLANGE_PORCA_M4 = 1.6  # Soma sobre 8,5 mm -> 10,1 mm local na junta (parede 1,4 mm/lado)

# Furos de acessórios no novo topo avançado
DIAMETRO_FURO_M5 = 4.5
DIAMETRO_FURO_HANDLE = 8.8
DIAMETRO_PINO_ARRI = 3.2
ESPACAMENTO_PINOS_ARRI = 15.0

FOLGA_ENCAIXE = 0.25
FOLGA_MEIA_MADEIRA = 0.20

# Diâmetros da peça de teste M4 (do mais largo ao mais apertado)
DIAMETROS_TESTE_M4 = [3.8, 3.6, 3.5, 3.4, 3.2]


def configurar_cena_mm():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    cena = bpy.context.scene
    cena.unit_settings.system = "METRIC"
    cena.unit_settings.scale_length = 0.001
    cena.unit_settings.length_unit = "MILLIMETERS"
    return cena


def criar_colecao(nome, cena, oculta_viewport=False, oculta_render=False):
    col = bpy.data.collections.new(nome)
    cena.collection.children.link(col)
    col.hide_viewport = oculta_viewport
    col.hide_render = oculta_render
    return col


def mover_para_colecao(objeto, colecao):
    for c in list(objeto.users_collection):
        c.objects.unlink(objeto)
    colecao.objects.link(objeto)


def criar_material_pbr(nome, cor_rgba, metalico=0.65, rugosidade=0.38):
    mat = bpy.data.materials.new(name=nome)
    mat.use_nodes = True
    principled = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    principled.inputs["Base Color"].default_value = cor_rgba
    principled.inputs["Metallic"].default_value = metalico
    principled.inputs["Roughness"].default_value = rugosidade
    mat.diffuse_color = cor_rgba
    return mat


def aplicar_material(objeto, material):
    objeto.data.materials.clear()
    objeto.data.materials.append(material)


def _garantir_anti_horario(pontos):
    area = 0.0
    n = len(pontos)
    for i in range(n):
        x1, y1 = pontos[i]
        x2, y2 = pontos[(i + 1) % n]
        area += (x1 * y2) - (x2 * y1)
    return list(reversed(pontos)) if area < 0.0 else list(pontos)


def arredondar_poligono_2d(pontos, raios, segmentos=8):
    """Arredonda apenas cantos no plano 2D (nunca cria chanfro no eixo de extrusão Z!)."""
    if isinstance(raios, (int, float)):
        lista_r = [float(raios)] * len(pontos)
    else:
        lista_r = [float(r) for r in raios]
    contorno = []
    n = len(pontos)
    for i in range(n):
        p_ant = Vector(pontos[(i - 1) % n])
        p_at = Vector(pontos[i])
        p_pr = Vector(pontos[(i + 1) % n])
        v1 = p_ant - p_at
        v2 = p_pr - p_at
        r = lista_r[i]
        if r <= 1e-4 or v1.length <= 1e-4 or v2.length <= 1e-4:
            contorno.append((p_at.x, p_at.y))
            continue
        u1 = v1.normalized()
        u2 = v2.normalized()
        dot = max(-0.9999, min(0.9999, u1.dot(u2)))
        ang = math.acos(dot)
        if abs(ang - math.pi) < 1e-3 or ang < 1e-3:
            contorno.append((p_at.x, p_at.y))
            continue
        tg = math.tan(ang / 2.0)
        dt = r / tg
        lim = 0.45 * min(v1.length, v2.length)
        if dt > lim:
            dt = lim
            r = dt * tg
        t1 = p_at + u1 * dt
        t2 = p_at + u2 * dt
        bis = (u1 + u2).normalized()
        ctr = p_at + bis * (r / math.sin(ang / 2.0))
        a1 = math.atan2(t1.y - ctr.y, t1.x - ctr.x)
        a2 = math.atan2(t2.y - ctr.y, t2.x - ctr.x)
        delta = a2 - a1
        while delta <= -math.pi:
            delta += 2.0 * math.pi
        while delta > math.pi:
            delta -= 2.0 * math.pi
        for s in range(segmentos + 1):
            a = a1 + delta * (s / float(segmentos))
            contorno.append((ctr.x + r * math.cos(a), ctr.y + r * math.sin(a)))
    limpo = []
    for pt in contorno:
        if not limpo or math.hypot(pt[0] - limpo[-1][0], pt[1] - limpo[-1][1]) > 1e-3:
            limpo.append(pt)
    if len(limpo) > 2 and math.hypot(limpo[0][0] - limpo[-1][0], limpo[0][1] - limpo[-1][1]) <= 1e-3:
        limpo.pop()
    return _garantir_anti_horario(limpo)


def _vincular_bmesh(nome, bm):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    malha = bpy.data.meshes.new(nome)
    bm.to_mesh(malha)
    bm.free()
    malha.update()
    obj = bpy.data.objects.new(nome, malha)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def criar_prisma_xy(nome, pontos, raios, z_min, z_max, segmentos=8):
    contorno = arredondar_poligono_2d(pontos, raios, segmentos=segmentos)
    bm = bmesh.new()
    v_inf = [bm.verts.new((x, y, z_min)) for x, y in contorno]
    v_sup = [bm.verts.new((x, y, z_max)) for x, y in contorno]
    bm.faces.new(list(reversed(v_inf)))
    bm.faces.new(v_sup)
    n = len(contorno)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([v_inf[i], v_inf[j], v_sup[j], v_sup[i]])
    return _vincular_bmesh(nome, bm)


def criar_caixa(nome, x_min, x_max, y_min, y_max, z_min, z_max):
    return criar_prisma_xy(
        nome, [(x_min, y_min), (x_max, y_min), (x_max, y_max), (x_min, y_max)], 0.0, z_min, z_max, segmentos=1
    )


def criar_cilindro(nome, centro, diametro, comprimento, eixo="Z", segmentos=28):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segmentos,
        radius1=diametro / 2.0,
        radius2=diametro / 2.0,
        depth=comprimento,
    )
    if eixo == "X":
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2.0, 3, "Y"))
    elif eixo == "Y":
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2.0, 3, "X"))
    bmesh.ops.translate(bm, verts=bm.verts, vec=Vector(centro))
    return _vincular_bmesh(nome, bm)


def criar_bolso_porca_m4(nome, x, y, z_centro, dir_y, y_saida):
    """Cria bolso lateral para porca sextavada M4 (faces paralelas a X)."""
    meia = LARGURA_PORCA_M4 / 2.0
    r_v = LARGURA_PORCA_M4 / math.sqrt(3.0)
    z0 = z_centro - ALTURA_PORCA_M4 / 2.0
    z1 = z_centro + ALTURA_PORCA_M4 / 2.0
    if dir_y > 0:
        pts = [(x - meia, y_saida), (x - meia, y - r_v / 2.0), (x, y - r_v), (x + meia, y - r_v / 2.0), (x + meia, y_saida)]
    else:
        pts = [(x - meia, y + r_v / 2.0), (x - meia, y_saida), (x + meia, y_saida), (x + meia, y + r_v / 2.0), (x, y + r_v)]
    return criar_prisma_xy(nome, pts, 0.0, z0, z1, segmentos=1)


def remover_objeto(objeto):
    malha = objeto.data if objeto.type == "MESH" else None
    bpy.data.objects.remove(objeto, do_unlink=True)
    if malha is not None and malha.users == 0:
        bpy.data.meshes.remove(malha)


def duplicar_objeto(objeto, novo_nome):
    copia = objeto.copy()
    copia.data = objeto.data.copy()
    copia.name = novo_nome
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


def construir_mascara(nome, caixas):
    m = criar_caixa(f"{nome}_0", *caixas[0])
    for i, d in enumerate(caixas[1:], 1):
        aplicar_booleano(m, criar_caixa(f"{nome}_{i}", *d), operacao="UNION")
    return m


def apoiar_em_z_zero(objeto, cx, cy):
    bpy.context.view_layer.update()
    coords = [objeto.matrix_world @ Vector(c) for c in objeto.bound_box]
    min_x, max_x = min(v.x for v in coords), max(v.x for v in coords)
    min_y, max_y = min(v.y for v in coords), max(v.y for v in coords)
    min_z = min(v.z for v in coords)
    objeto.location.x += cx - (min_x + max_x) / 2.0
    objeto.location.y += cy - (min_y + max_y) / 2.0
    objeto.location.z -= min_z
    bpy.ops.object.select_all(action="DESELECT")
    objeto.select_set(True)
    bpy.context.view_layer.objects.active = objeto
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


def exportar_stl_mm(objetos, caminho):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objetos:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objetos[0]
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


def importar_original_reforcado():
    """Importa CAGE+v2.stl com reforço lateral externo (+2,5 mm) mantendo cavidade interna intacta."""
    bpy.ops.wm.stl_import(filepath=CAMINHO_STL_ORIGINAL)
    obj = bpy.context.active_object
    obj.name = "Original_Reforcado_Temp"
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    for v in bm.verts:
        if v.co.x <= (X_ORIG_ESQ_EXT + 0.5):
            v.co.x -= REFORCO_X
        elif v.co.x >= (X_ORIG_DIR_EXT - 0.5):
            v.co.x += REFORCO_X
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return obj


def construir_base_reta_sem_chanfro_z(original_ref, flange_extra=0.0):
    """Extrai a Base_Inferior e elimina 100% do chanfro inferior em Z ('canoa') para evitar warp no PETG."""
    base = duplicar_objeto(original_ref, "Base_Inferior")
    mascara_base = construir_mascara(
        "Mascara_Base",
        [
            (-95.0, 95.0, -50.0, 50.0, -70.0, Z_CORTE_INF),
            (-62.0, 63.0, -50.0, 50.0, Z_CORTE_INF - 1.0, -38.0),
        ],
    )
    aplicar_booleano(base, mascara_base, operacao="INTERSECT")

    # Corta a parte inferior chanfrada abaixo de Z_CORTE_CANOA (-50.2) usando booleano limpo
    # e projeta a face inferior plana de -50.2 exatamente reto para baixo até Z_BASE_INF (-56.5)!
    corte_canoa = criar_caixa("Corte_Canoa", -100.0, 100.0, -60.0, 60.0, -90.0, Z_CORTE_CANOA)
    aplicar_booleano(base, corte_canoa, operacao="DIFFERENCE")

    bm = bmesh.new()
    bm.from_mesh(base.data)
    bm.faces.ensure_lookup_table()
    # Seleciona todas as faces planas exatamente no plano Z = Z_CORTE_CANOA (normais apontando para -Z)
    faces_piso = [
        f for f in bm.faces
        if f.normal.z < -0.95 and all(abs(v.co.z - Z_CORTE_CANOA) < 0.05 for v in f.verts)
    ]
    if not faces_piso:
        bm.free()
        raise RuntimeError("Não encontrou faces planas em Z_CORTE_CANOA para extrudar a base reta!")

    delta_z = Z_BASE_INF - Z_CORTE_CANOA  # -6.3 mm reto vertical!
    res = bmesh.ops.extrude_face_region(bm, geom=faces_piso)
    verts_ext = [g for g in res["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=verts_ext, vec=Vector((0.0, 0.0, delta_z)))
    # Remove as faces originais duplicadas dentro do volume após extrusão em região
    bmesh.ops.delete(bm, geom=faces_piso, context="FACES_ONLY")
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(base.data)
    bm.free()
    base.data.update()

    # Refaz o rebaixo inferior do parafuso 1/4"-20 exatamente no centro medido do CAGE+v2.stl
    rebaixo_tripe = criar_cilindro(
        "Corte_Rebaixo_Tripe_1_4",
        (X_TRIPE_ORIG, Y_TRIPE_ORIG, (Z_BASE_INF - 1.0 + (Z_BASE_INF + 4.5)) / 2.0),
        16.0,
        5.5,
        eixo="Z",
        segmentos=36,
    )
    aplicar_booleano(base, rebaixo_tripe, operacao="DIFFERENCE")

    # Se usar porca sextavada M4, adiciona flange externo reto na zona das colunas
    if flange_extra > 0.0:
        fl_esq = criar_caixa("Fl_Base_Esq", X_ESQ_EXT - flange_extra, X_ESQ_EXT + 0.5, -26.5, 5.2, Z_BASE_INF, Z_CORTE_INF)
        fl_dir = criar_caixa("Fl_Base_Dir", X_DIR_EXT - 0.5, X_DIR_EXT + flange_extra, -14.4, 30.5, Z_BASE_INF, Z_CORTE_INF)
        aplicar_booleano(base, fl_esq, operacao="UNION")
        aplicar_booleano(base, fl_dir, operacao="UNION")

    return base


def criar_tampa_avancada_plana(nome, z_inf, z_sup, x_esq_ext, x_dir_ext, incluir_furos=True):
    """Cria laje superior plana (zero chanfro Z) avançada para frente (-Y), livrando todos os botões."""
    # Polígono em U voltado para FRENTE (-Y):
    # Aba esquerda sobre Coluna_Grip (-X), ponte frontal em Y = [-30.0, -10.0], aba direita sobre Coluna_Portas (+X)
    # Toda a região central-traseira (Y > -10.0) fica 100% aberta para botões, dial de modos, EVF e hot shoe!
    contorno = [
        (x_esq_ext, -20.0),
        (-44.0, -20.0),
        (-44.0, -30.0),
        (46.0, -30.0),
        (46.0, -20.0),
        (x_dir_ext, -20.0),
        (x_dir_ext, 23.5),
        (54.0, 23.5),
        (54.0, -10.0),
        (-48.0, -10.0),
        (-48.0, 18.0),
        (x_esq_ext, 18.0),
    ]
    raios = [2.0, 3.0, 4.0, 4.0, 3.0, 2.0, 2.0, 3.0, 4.0, 4.0, 3.0, 2.0]
    tampa = criar_prisma_xy(nome, contorno, raios, z_inf, z_sup, segmentos=8)

    if incluir_furos:
        z_meio = (z_inf + z_sup) / 2.0
        esp = z_sup - z_inf
        cortes = [
            # Furo central do handle 3/8"-16 alinhado ao eixo óptico (X = +13.10)
            criar_cilindro("Corte_Handle_3_8", (X_TRIPE_ORIG, -20.0, z_meio), DIAMETRO_FURO_HANDLE, esp + 2.0, eixo="Z"),
            # 2 furos guia ARRI (espaçamento 15 mm centro-a-centro)
            criar_cilindro("Corte_ARRI_1", (X_TRIPE_ORIG - 7.5, -20.0, z_sup - 1.5), DIAMETRO_PINO_ARRI, 5.0, eixo="Z"),
            criar_cilindro("Corte_ARRI_2", (X_TRIPE_ORIG + 7.5, -20.0, z_sup - 1.5), DIAMETRO_PINO_ARRI, 5.0, eixo="Z"),
        ]
        # 5 furos M5 na face frontal avançada (Y = -30.0)
        for idx, fx in enumerate([-26.0, -13.0, 0.0, 26.0, 38.0]):
            cortes.append(criar_cilindro(f"Corte_M5_Fr_{idx}", (fx, -27.5, z_meio), DIAMETRO_FURO_M5, 7.0, eixo="Y"))
        # Furos M5 verticais no topo da ponte
        for idx, (fx, fy) in enumerate([(-34.0, -20.0), (-20.0, -20.0), (-6.0, -20.0), (30.0, -20.0), (40.0, -20.0), (-56.0, 4.0), (60.0, 4.0)]):
            cortes.append(criar_cilindro(f"Corte_M5_Tp_{idx}", (fx, fy, z_meio), DIAMETRO_FURO_M5, esp + 2.0, eixo="Z"))

        for c in cortes:
            aplicar_booleano(tampa, c, operacao="DIFFERENCE")

    return tampa


def adicionar_juntas_inferiores(base, col_grip, col_portas, usar_porca_m4=False):
    """Aplica espigas de alinhamento e 4 juntas M4 inferiores (rosca direta Ø3,4 ou porca sextavada M4)."""
    flange = FLANGE_PORCA_M4 if usar_porca_m4 else 0.0
    desloc_x = flange / 2.0
    x_g = X_ESQ_MEIO - desloc_x
    x_p = X_DIR_MEIO + desloc_x

    # Espigas de alinhamento
    for rot, col_obj, cx, cy, ly in [("Esq", col_grip, X_ESQ_MEIO, -12.5, 2.0), ("Dir", col_portas, X_DIR_MEIO, 5.0, 4.0)]:
        esp = criar_caixa(f"Espiga_Inf_{rot}", cx - 1.8, cx + 1.8, cy - ly, cy + ly, Z_CORTE_INF - 0.6, Z_CORTE_INF + 1.8)
        aplicar_booleano(base, esp, operacao="UNION")
        cav = criar_caixa(
            f"Cavidade_Inf_{rot}",
            cx - 1.8 - FOLGA_ENCAIXE,
            cx + 1.8 + FOLGA_ENCAIXE,
            cy - ly - FOLGA_ENCAIXE,
            cy + ly + FOLGA_ENCAIXE,
            Z_CORTE_INF - 0.5,
            Z_CORTE_INF + 2.2,
        )
        aplicar_booleano(col_obj, cav, operacao="DIFFERENCE")

    if usar_porca_m4:
        fl_g = criar_caixa("Fl_ColG_Inf", X_ESQ_EXT - flange, X_ESQ_EXT + 0.5, -26.5, 5.2, Z_CORTE_INF, Z_CORTE_INF + 14.0)
        fl_p = criar_caixa("Fl_ColP_Inf", X_DIR_EXT - 0.5, X_DIR_EXT + flange, -14.4, 30.5, Z_CORTE_INF, Z_CORTE_INF + 14.0)
        aplicar_booleano(col_grip, fl_g, operacao="UNION")
        aplicar_booleano(col_portas, fl_p, operacao="UNION")

    parafusos = [
        ("Grip_1", col_grip, x_g, -17.8, -1, -28.5),
        ("Grip_2", col_grip, x_g, -0.8, 1, 7.5),
        ("Portas_1", col_portas, x_p, -9.8, -1, -16.5),
        ("Portas_2", col_portas, x_p, 26.8, 1, 32.5),
    ]
    guias = []
    for rot, col_obj, px, py, dir_y, y_saida in parafusos:
        passante = criar_cilindro(f"Pass_Inf_{rot}", (px, py, (Z_BASE_INF + Z_CORTE_INF) / 2.0), DIAMETRO_PASSANTE_M4, (Z_CORTE_INF - Z_BASE_INF) + 2.0, eixo="Z")
        esc = criar_cilindro(f"Esc_Inf_{rot}", (px, py, Z_BASE_INF + (PROFUNDIDADE_ESCAREADO_M4 - 1.0) / 2.0), DIAMETRO_ESCAREADO_M4, PROFUNDIDADE_ESCAREADO_M4 + 1.0, eixo="Z")
        aplicar_booleano(base, passante, operacao="DIFFERENCE")
        aplicar_booleano(base, esc, operacao="DIFFERENCE")

        if usar_porca_m4:
            z_porca = Z_CORTE_INF + 8.0
            furo_col = criar_cilindro(f"PassCol_Inf_{rot}", (px, py, (Z_CORTE_INF - 1.0 + z_porca + 5.5) / 2.0), DIAMETRO_PASSANTE_M4, (z_porca + 5.5) - (Z_CORTE_INF - 1.0), eixo="Z")
            bolso = criar_bolso_porca_m4(f"Bolso_Inf_{rot}", px, py, z_porca, dir_y, y_saida)
            aplicar_booleano(col_obj, furo_col, operacao="DIFFERENCE")
            aplicar_booleano(col_obj, bolso, operacao="DIFFERENCE")
            porca = criar_cilindro(f"Guia_Porca_Inf_{rot}", (px, py, z_porca), LARGURA_PORCA_M4 / math.cos(math.pi / 6.0) - 0.3, ALTURA_PORCA_M4 - 0.4, eixo="Z", segmentos=6)
            guias.append(porca)
        else:
            piloto = criar_cilindro(f"Pil_Inf_{rot}", (px, py, Z_CORTE_INF + 5.5), DIAMETRO_PILOTO_M4_APERTADO, 13.0, eixo="Z")
            aplicar_booleano(col_obj, piloto, operacao="DIFFERENCE")

        haste = criar_cilindro(f"Guia_Parafuso_Inf_{rot}", (px, py, Z_BASE_INF + PROFUNDIDADE_ESCAREADO_M4 + 8.0), 4.0, 16.0, eixo="Z", segmentos=16)
        cab = criar_cilindro(f"Guia_Cabeca_Inf_{rot}", (px, py, Z_BASE_INF + PROFUNDIDADE_ESCAREADO_M4 / 2.0), 7.0, 3.6, eixo="Z", segmentos=20)
        guias.extend([haste, cab])

    return guias


def gerar_versao_03_topo_avancado():
    """Versão 03: Base reta sem chanfro Z + colunas originais reforçadas + novo topo avançado para frente."""
    ident = "03_reforcada_topo_avancado_frente_4_partes"
    print(f"\n=== Gerando: {ident} ===")
    cena = configurar_cena_mm()
    col_mont = criar_colecao("01_Gaiola_4_Partes_Montada", cena)
    col_mesa = criar_colecao("02_Mesa_Impressao_Deitada", cena)
    col_ferr = criar_colecao("03_Parafusos_Guia", cena)

    mat_escuro = criar_material_pbr("Material_Corpo_Base_Topo", (0.14, 0.16, 0.19, 1.0))
    mat_col = criar_material_pbr("Material_Colunas", (0.17, 0.20, 0.24, 1.0))
    mat_inox = criar_material_pbr("Material_Parafuso_Inox", (0.85, 0.87, 0.90, 1.0), metalico=0.95, rugosidade=0.22)

    orig = importar_original_reforcado()
    base = construir_base_reta_sem_chanfro_z(orig, flange_extra=0.0)

    # Colunas originais reforçadas (8,5 mm) com aba externa meia-madeira [27..32]
    col_grip = duplicar_objeto(orig, "Coluna_Grip")
    aplicar_booleano(
        col_grip,
        construir_mascara(
            "Mascara_Grip",
            [(-95.0, -61.0, -50.0, 50.0, Z_CORTE_INF, Z_CORTE_SUP_BASE), (-95.0, X_ESQ_MEIO, -50.0, 50.0, Z_CORTE_SUP_BASE - 0.5, Z_CORTE_SUP_TOPO)],
        ),
        operacao="INTERSECT",
    )
    col_portas = duplicar_objeto(orig, "Coluna_Portas")
    aplicar_booleano(
        col_portas,
        construir_mascara(
            "Mascara_Portas",
            [(62.0, 95.0, -50.0, 50.0, Z_CORTE_INF, Z_CORTE_SUP_BASE), (X_DIR_MEIO, 95.0, -50.0, 50.0, Z_CORTE_SUP_BASE - 0.5, Z_CORTE_SUP_TOPO)],
        ),
        operacao="INTERSECT",
    )
    remover_objeto(orig)

    # Novo topo avançado para frente (-Y) com braços conectando nos encaixes meia-madeira em Z = +27..+32
    tampa = criar_tampa_avancada_plana("Tampa_Superior", Z_TAMPA_RETA_INF, Z_TAMPA_RETA_SUP, X_ESQ_EXT, X_DIR_EXT, incluir_furos=True)

    # Braço esquerdo subindo da junta meia-madeira (X_ESQ_MEIO+folga .. X_ESQ_INT, Z=27..42.5)
    braco_esq_inf = criar_caixa("Braco_Esq_Meia", X_ESQ_MEIO + FOLGA_MEIA_MADEIRA, X_ESQ_INT, -2.7, 18.0, Z_CORTE_SUP_BASE, Z_CORTE_SUP_TOPO + 0.5)
    braco_esq_sup = criar_caixa("Braco_Esq_Pilar", X_ESQ_EXT, X_ESQ_INT, -2.7, 18.0, Z_CORTE_SUP_TOPO + FOLGA_MEIA_MADEIRA, Z_TAMPA_RETA_INF + 0.6)
    # Braço direito subindo da junta meia-madeira (X_DIR_INT .. X_DIR_MEIO-folga, Z=27..42.5)
    braco_dir_inf = criar_caixa("Braco_Dir_Meia", X_DIR_INT, X_DIR_MEIO - FOLGA_MEIA_MADEIRA, -14.4, 23.5, Z_CORTE_SUP_BASE, Z_CORTE_SUP_TOPO + 0.5)
    braco_dir_sup = criar_caixa("Braco_Dir_Pilar", X_DIR_INT, X_DIR_EXT, -14.4, 23.5, Z_CORTE_SUP_TOPO + FOLGA_MEIA_MADEIRA, Z_TAMPA_RETA_INF + 0.6)

    for b in [braco_esq_inf, braco_esq_sup, braco_dir_inf, braco_dir_sup]:
        aplicar_booleano(tampa, b, operacao="UNION")

    guias = adicionar_juntas_inferiores(base, col_grip, col_portas, usar_porca_m4=False)

    # 4 parafusos horizontais M3 travando a meia-madeira superior (Z = 29,5)
    for rot, col_obj, sinal, x_ext, x_meio, x_int, py in [
        ("Grip_1", col_grip, -1.0, X_ESQ_EXT, X_ESQ_MEIO, X_ESQ_INT, 2.5),
        ("Grip_2", col_grip, -1.0, X_ESQ_EXT, X_ESQ_MEIO, X_ESQ_INT, 13.5),
        ("Portas_1", col_portas, 1.0, X_DIR_EXT, X_DIR_MEIO, X_DIR_INT, -8.0),
        ("Portas_2", col_portas, 1.0, X_DIR_EXT, X_DIR_MEIO, X_DIR_INT, 16.0),
    ]:
        aplicar_booleano(col_obj, criar_cilindro(f"Pass_S_{rot}", ((x_ext + x_meio) / 2.0, py, Z_PARAFUSO_SUP_MEIA), 3.3, abs(x_ext - x_meio) + 2.0, eixo="X"), "DIFFERENCE")
        aplicar_booleano(col_obj, criar_cilindro(f"Esc_S_{rot}", (x_ext - sinal * 0.7, py, Z_PARAFUSO_SUP_MEIA), 6.0, 3.4, eixo="X"), "DIFFERENCE")
        aplicar_booleano(tampa, criar_cilindro(f"Pil_S_{rot}", ((x_meio + x_int) / 2.0, py, Z_PARAFUSO_SUP_MEIA), 2.55, abs(x_int - x_meio) + 2.0, eixo="X"), "DIFFERENCE")
        guias.append(criar_cilindro(f"Guia_Parafuso_Sup_{rot}", ((x_ext + x_int) / 2.0, py, Z_PARAFUSO_SUP_MEIA), 3.0, 7.8, eixo="X", segmentos=16))
        guias.append(criar_cilindro(f"Guia_Cabeca_Sup_{rot}", (x_ext - sinal * 1.1, py, Z_PARAFUSO_SUP_MEIA), 5.4, 2.0, eixo="X", segmentos=20))

    return _finalizar_e_exportar_versao(
        ident,
        "Base reforçada reta (sem chanfro Z) + colunas originais reforçadas (M4 Ø3,4) + topo avançado para frente livrando botões",
        "Inferior: 4× M4×18 mm Allen (piloto Ø3,4 mm) | Superior: 4× M3×8 mm Allen horizontais",
        [base, col_grip, col_portas, tampa],
        [mat_escuro, mat_col, mat_col, mat_escuro],
        guias,
        mat_inox,
        None,
        col_mont,
        col_mesa,
        col_ferr,
        tampa_invertida=True,
    )


def gerar_versao_colunas_altas_topo_reto(usar_porca_m4=False):
    """Versão 04 (rosca direta M4 Ø3,4) ou 05 (porca sextavada M4): colunas altas retas + topo 100% reto."""
    ident = "05_reforcada_colunas_altas_topo_reto_porca_m4" if usar_porca_m4 else "04_reforcada_colunas_altas_topo_reto_rosca_m4"
    print(f"\n=== Gerando: {ident} ===")
    cena = configurar_cena_mm()
    col_mont = criar_colecao("01_Gaiola_4_Partes_Montada", cena)
    col_mesa = criar_colecao("02_Mesa_Impressao_Deitada", cena)
    col_ferr = criar_colecao("03_Parafusos_Guia", cena)

    mat_escuro = criar_material_pbr("Material_Corpo_Base_Topo", (0.14, 0.16, 0.19, 1.0))
    mat_col = criar_material_pbr("Material_Colunas", (0.17, 0.20, 0.24, 1.0))
    mat_inox = criar_material_pbr("Material_Parafuso_Inox", (0.85, 0.87, 0.90, 1.0), metalico=0.95, rugosidade=0.22)
    mat_porca = criar_material_pbr("Material_Porca_Latao", (0.86, 0.66, 0.25, 1.0), metalico=0.95, rugosidade=0.26)

    flange = FLANGE_PORCA_M4 if usar_porca_m4 else 0.0
    desloc_x = flange / 2.0

    orig = importar_original_reforcado()
    base = construir_base_reta_sem_chanfro_z(orig, flange_extra=flange)

    # Extrai as colunas até Z = +27.0 e prolonga RETAS para cima até Z = +42.2 (vão interno 90,2 mm!)
    col_grip = duplicar_objeto(orig, "Coluna_Grip")
    aplicar_booleano(col_grip, criar_caixa("Masc_G", -95.0, -61.0, -50.0, 50.0, Z_CORTE_INF, Z_CORTE_SUP_BASE), "INTERSECT")
    prolong_g = criar_caixa("Prolong_Grip", X_ESQ_EXT, X_ESQ_INT, -2.7, 18.0, Z_CORTE_SUP_BASE - 0.5, Z_TAMPA_RETA_INF)
    aplicar_booleano(col_grip, prolong_g, "UNION")

    col_portas = duplicar_objeto(orig, "Coluna_Portas")
    aplicar_booleano(col_portas, criar_caixa("Masc_P", 62.0, 95.0, -50.0, 50.0, Z_CORTE_INF, Z_CORTE_SUP_BASE), "INTERSECT")
    prolong_p = criar_caixa("Prolong_Portas", X_DIR_INT, X_DIR_EXT, -14.4, 23.5, Z_CORTE_SUP_BASE - 0.5, Z_TAMPA_RETA_INF)
    aplicar_booleano(col_portas, prolong_p, "UNION")
    remover_objeto(orig)

    # Tampa superior 100% RETA e plana (8,0 mm espessura, ZERO chanfro Z) avançada para frente (-Y)
    tampa = criar_tampa_avancada_plana(
        "Tampa_Superior",
        Z_TAMPA_RETA_INF,
        Z_TAMPA_RETA_SUP,
        X_ESQ_EXT - flange,
        X_DIR_EXT + flange,
        incluir_furos=True,
    )

    guias = adicionar_juntas_inferiores(base, col_grip, col_portas, usar_porca_m4=usar_porca_m4)

    # Juntas superiores verticais M4 (espiga na coluna + cavidade na tampa + 4 parafusos M4 de cima para baixo)
    if usar_porca_m4:
        fl_gs = criar_caixa("Fl_ColG_Sup", X_ESQ_EXT - flange, X_ESQ_EXT + 0.5, -2.7, 18.0, Z_TAMPA_RETA_INF - 14.0, Z_TAMPA_RETA_INF)
        fl_ps = criar_caixa("Fl_ColP_Sup", X_DIR_EXT - 0.5, X_DIR_EXT + flange, -14.4, 23.5, Z_TAMPA_RETA_INF - 14.0, Z_TAMPA_RETA_INF)
        aplicar_booleano(col_grip, fl_gs, "UNION")
        aplicar_booleano(col_portas, fl_ps, "UNION")

    for rot, col_obj, cx, cy, ly in [("Esq", col_grip, X_ESQ_MEIO, 7.5, 2.4), ("Dir", col_portas, X_DIR_MEIO, 4.5, 4.5)]:
        esp = criar_caixa(f"Espiga_Sup_{rot}", cx - 1.8, cx + 1.8, cy - ly, cy + ly, Z_TAMPA_RETA_INF - 0.5, Z_TAMPA_RETA_INF + 1.8)
        aplicar_booleano(col_obj, esp, "UNION")
        cav = criar_caixa(
            f"Cavidade_Sup_{rot}",
            cx - 1.8 - FOLGA_ENCAIXE,
            cx + 1.8 + FOLGA_ENCAIXE,
            cy - ly - FOLGA_ENCAIXE,
            cy + ly + FOLGA_ENCAIXE,
            Z_TAMPA_RETA_INF - 0.5,
            Z_TAMPA_RETA_INF + 2.2,
        )
        aplicar_booleano(tampa, cav, "DIFFERENCE")

    x_g = X_ESQ_MEIO - desloc_x
    x_p = X_DIR_MEIO + desloc_x
    for rot, col_obj, px, py, dir_y, y_saida in [
        ("Grip_1", col_grip, x_g, 2.0, -1, -5.0),
        ("Grip_2", col_grip, x_g, 13.0, 1, 20.5),
        ("Portas_1", col_portas, x_p, -9.5, -1, -17.0),
        ("Portas_2", col_portas, x_p, 18.5, 1, 26.0),
    ]:
        aplicar_booleano(tampa, criar_cilindro(f"Pass_Sup_{rot}", (px, py, (Z_TAMPA_RETA_INF + Z_TAMPA_RETA_SUP) / 2.0), DIAMETRO_PASSANTE_M4, 10.0, eixo="Z"), "DIFFERENCE")
        aplicar_booleano(tampa, criar_cilindro(f"Esc_Sup_{rot}", (px, py, Z_TAMPA_RETA_SUP - (PROFUNDIDADE_ESCAREADO_M4 - 1.0) / 2.0), DIAMETRO_ESCAREADO_M4, PROFUNDIDADE_ESCAREADO_M4 + 1.0, eixo="Z"), "DIFFERENCE")

        if usar_porca_m4:
            z_porca = Z_TAMPA_RETA_INF - 8.0
            furo_col = criar_cilindro(f"PassCol_Sup_{rot}", (px, py, (z_porca - 5.5 + Z_TAMPA_RETA_INF + 1.0) / 2.0), DIAMETRO_PASSANTE_M4, (Z_TAMPA_RETA_INF + 1.0) - (z_porca - 5.5), eixo="Z")
            bolso = criar_bolso_porca_m4(f"Bolso_Sup_{rot}", px, py, z_porca, dir_y, y_saida)
            aplicar_booleano(col_obj, furo_col, "DIFFERENCE")
            aplicar_booleano(col_obj, bolso, "DIFFERENCE")
            guias.append(criar_cilindro(f"Guia_Porca_Sup_{rot}", (px, py, z_porca), LARGURA_PORCA_M4 / math.cos(math.pi / 6.0) - 0.3, ALTURA_PORCA_M4 - 0.4, eixo="Z", segmentos=6))
        else:
            aplicar_booleano(col_obj, criar_cilindro(f"Pil_Sup_{rot}", (px, py, Z_TAMPA_RETA_INF - 5.5), DIAMETRO_PILOTO_M4_APERTADO, 13.0, eixo="Z"), "DIFFERENCE")

        guias.append(criar_cilindro(f"Guia_Parafuso_Sup_{rot}", (px, py, Z_TAMPA_RETA_SUP - PROFUNDIDADE_ESCAREADO_M4 - 8.0), 4.0, 16.0, eixo="Z", segmentos=16))
        guias.append(criar_cilindro(f"Guia_Cabeca_Sup_{rot}", (px, py, Z_TAMPA_RETA_SUP - PROFUNDIDADE_ESCAREADO_M4 / 2.0), 7.0, 3.6, eixo="Z", segmentos=20))

    desc = (
        "Base reta sem chanfro Z + colunas altas retas + tampa 100% reta avançada para frente + 8 porcas sextavadas M4"
        if usar_porca_m4
        else "Base reta sem chanfro Z + colunas altas retas + tampa 100% reta avançada para frente + 8 parafusos M4 rosca direta (Ø3,4)"
    )
    ferr = (
        "8× M4×18 mm Allen DIN 912 + 8× porca sextavada M4 DIN 934"
        if usar_porca_m4
        else "8× M4×18 mm Allen DIN 912 (rosca direta piloto Ø3,4 mm)"
    )
    return _finalizar_e_exportar_versao(
        ident,
        desc,
        ferr,
        [base, col_grip, col_portas, tampa],
        [mat_escuro, mat_col, mat_col, mat_escuro],
        guias,
        mat_inox,
        mat_porca,
        col_mont,
        col_mesa,
        col_ferr,
        tampa_invertida=False,
        colunas_face_interna=usar_porca_m4,
    )


def _finalizar_e_exportar_versao(
    ident,
    descricao,
    ferragens,
    pecas,
    materiais,
    guias,
    mat_inox,
    mat_porca,
    col_mont,
    col_mesa,
    col_ferr,
    tampa_invertida=True,
    colunas_face_interna=False,
):
    for p, m in zip(pecas, materiais):
        mover_para_colecao(p, col_mont)
        aplicar_material(p, m)

    for g in guias:
        mover_para_colecao(g, col_ferr)
        aplicar_material(g, mat_porca if (mat_porca and "Porca" in g.name) else mat_inox)

    rel_pecas = []
    for p in pecas:
        info = validar_malha(p)
        rel_pecas.append(info)
        print(
            f"  [MALHA] {info['nome']}: estanque={info['estanque']} | "
            f"nm={info['arestas_nao_manifold']} | ab={info['arestas_abertas']} | "
            f"vol={info['volume_cm3']} cm³ | dims={info['dimensoes_mm']} mm"
        )
        if not info["estanque"]:
            raise RuntimeError(f"Malha não estanque em {ident}/{info['nome']}: {info}")

    # Se tiver flange externo nas pontas (versão 05 com porcas M4), apoia a coluna pela face INTERNA (100% plana!)
    rot_grip = (0.0, -math.pi / 2.0, 0.0) if colunas_face_interna else (0.0, math.pi / 2.0, 0.0)
    rot_portas = (0.0, math.pi / 2.0, 0.0) if colunas_face_interna else (0.0, -math.pi / 2.0, 0.0)
    orientacoes = {
        "Base_Inferior": (0.0, -54.0, (0.0, 0.0, 0.0)),
        "Tampa_Superior": (0.0, 54.0, (math.pi, 0.0, 0.0) if tampa_invertida else (0.0, 0.0, 0.0)),
        "Coluna_Grip": (-128.0, 0.0, rot_grip),
        "Coluna_Portas": (128.0, 0.0, rot_portas),
    }
    copias_imp = []
    for p, m in zip(pecas, materiais):
        c = duplicar_objeto(p, f"{p.name}_Impressao")
        mover_para_colecao(c, col_mesa)
        aplicar_material(c, m)
        cx, cy, rot = orientacoes[p.name]
        c.rotation_euler = rot
        apoiar_em_z_zero(c, cx, cy)
        copias_imp.append(c)

    pasta_stl_v = os.path.join(PASTA_STL, ident)
    os.makedirs(pasta_stl_v, exist_ok=True)
    mapa = {
        "Base_Inferior_Impressao": "base_inferior.stl",
        "Coluna_Grip_Impressao": "coluna_grip.stl",
        "Coluna_Portas_Impressao": "coluna_portas.stl",
        "Tampa_Superior_Impressao": "tampa_superior.stl",
    }
    stls = {}
    for c in copias_imp:
        stls[mapa[c.name]] = exportar_stl_mm([c], os.path.join(pasta_stl_v, mapa[c.name]))

    # Conjunto montado com base apoiada em Z = 0
    copias_mont = []
    for p in pecas:
        cm = duplicar_objeto(p, f"{p.name}_TempMont")
        cm.location.z -= Z_BASE_INF
        copias_mont.append(cm)
    stls["conjunto_montado.stl"] = exportar_stl_mm(copias_mont, os.path.join(pasta_stl_v, "conjunto_montado.stl"))
    for cm in copias_mont:
        remover_objeto(cm)

    col_mesa.hide_viewport = True
    col_mesa.hide_render = True
    col_ferr.hide_viewport = True
    col_ferr.hide_render = True

    os.makedirs(PASTA_BLEND, exist_ok=True)
    caminho_blend = os.path.join(PASTA_BLEND, f"{ident}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=caminho_blend)

    return {
        "identificador": ident,
        "descricao": descricao,
        "ferragens": ferragens,
        "arquivo_blend": f"base_original_dividida/modelos_blend/{ident}.blend",
        "pecas": rel_pecas,
        "stls": stls,
    }


def _criar_texto_solido(nome, conteudo, pos_x, pos_y, z_base, altura_extrudada=0.9, tamanho=4.2):
    """Converte curva de texto Blender em malha 3D fechada para gravação legível na peça de teste."""
    curva = bpy.data.curves.new(name=f"Curva_{nome}", type="FONT")
    curva.body = conteudo
    curva.size = tamanho
    curva.align_x = "CENTER"
    curva.align_y = "CENTER"
    curva.extrude = altura_extrudada / 2.0
    curva.resolution_u = 4
    curva.space_character = 1.05
    obj_txt = bpy.data.objects.new(nome, curva)
    obj_txt.location = (pos_x, pos_y, z_base + altura_extrudada / 2.0)
    bpy.context.scene.collection.objects.link(obj_txt)

    bpy.ops.object.select_all(action="DESELECT")
    obj_txt.select_set(True)
    bpy.context.view_layer.objects.active = obj_txt
    bpy.ops.object.convert(target="MESH")

    bm = bmesh.new()
    bm.from_mesh(obj_txt.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj_txt.data)
    bm.free()
    obj_txt.data.update()
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return obj_txt


def gerar_peca_teste_m4():
    """Gera bloco de calibração M4 vertical com 5 furos (3.8 a 3.2 mm) e marcações em relevo no topo."""
    ident = "teste_rosca_m4_5_furos"
    print(f"\n=== Gerando peça de calibração: {ident} ===")
    cena = configurar_cena_mm()
    col_teste = criar_colecao("01_Peca_Teste_M4", cena)
    mat_bloco = criar_material_pbr("Material_Teste_PETG", (0.16, 0.22, 0.28, 1.0), metalico=0.15, rugosidade=0.45)

    # Bloco reto 86 × 20 × 16 mm (ZERO chanfro Z na base para imprimir reto em PETG!)
    larg_x = 86.0
    prof_y = 20.0
    alt_z = 16.0
    bloco = criar_prisma_xy(
        "Teste_Rosca_M4_5_Furos",
        [(-larg_x / 2.0, -prof_y / 2.0), (larg_x / 2.0, -prof_y / 2.0), (larg_x / 2.0, prof_y / 2.0), (-larg_x / 2.0, prof_y / 2.0)],
        2.5,
        0.0,
        alt_z,
        segmentos=8,
    )

    # 5 furos verticais (14 mm de profundidade, do mais largo 3.8 ao mais apertado 3.2)
    pos_xs = [-32.0, -16.0, 0.0, 16.0, 32.0]
    y_furo = -3.2
    y_texto = 5.0

    for idx, (px, diam) in enumerate(zip(pos_xs, DIAMETROS_TESTE_M4)):
        furo = criar_cilindro(f"Furo_Teste_{idx}", (px, y_furo, 9.5), diam, 15.0, eixo="Z", segmentos=36)
        aplicar_booleano(bloco, furo, operacao="DIFFERENCE")

        # Texto em relevo (penetra 0,4 mm no topo do bloco para união sólida e estanque!)
        rotulo = f"{diam:.1f}"
        txt_obj = _criar_texto_solido(f"Texto_{idx}", rotulo, px, y_texto, alt_z - 0.4, altura_extrudada=1.3, tamanho=4.6)
        aplicar_booleano(bloco, txt_obj, operacao="UNION")

    # Indicação "M4" na face frontal vertical (Y = -prof_y/2) ou discreta? Já está gravado no topo com os 5 valores!
    mover_para_colecao(bloco, col_teste)
    aplicar_material(bloco, mat_bloco)

    info = validar_malha(bloco)
    print(
        f"  [MALHA] {info['nome']}: estanque={info['estanque']} | "
        f"nm={info['arestas_nao_manifold']} | ab={info['arestas_abertas']} | "
        f"vol={info['volume_cm3']} cm³ | dims={info['dimensoes_mm']} mm"
    )
    if not info["estanque"]:
        raise RuntimeError(f"Malha não estanque na peça de teste M4: {info}")

    pasta_stl_t = os.path.join(PASTA_STL, ident)
    os.makedirs(pasta_stl_t, exist_ok=True)
    stl_info = exportar_stl_mm([bloco], os.path.join(pasta_stl_t, f"{ident}.stl"))

    caminho_blend = os.path.join(PASTA_BLEND, f"{ident}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=caminho_blend)

    return {
        "identificador": ident,
        "descricao": "Bloco vertical de teste para parafuso M4 com 5 furos calibrados (3.8, 3.6, 3.5, 3.4, 3.2 mm) e marcação em relevo",
        "diametros_mm": DIAMETROS_TESTE_M4,
        "arquivo_blend": f"base_original_dividida/modelos_blend/{ident}.blend",
        "peca": info,
        "stl": stl_info,
    }


def renderizar_vista(caminho_blend, nome_png, pos_cam, alvo, visiveis, lente=48.0, explodir=False):
    bpy.ops.wm.open_mainfile(filepath=caminho_blend)
    cena = bpy.context.scene
    for col in cena.collection.children:
        ativa = col.name in visiveis
        col.hide_viewport = not ativa
        col.hide_render = not ativa

    if explodir:
        desloc = {
            "Base_Inferior": (0.0, 0.0, -24.0),
            "Tampa_Superior": (0.0, 0.0, 26.0),
            "Coluna_Grip": (-22.0, 0.0, 0.0),
            "Coluna_Portas": (22.0, 0.0, 0.0),
        }
        for nome_obj, delta in desloc.items():
            obj = bpy.data.objects.get(nome_obj)
            if obj:
                obj.location += Vector(delta)
        col_pf = bpy.data.collections.get("03_Parafusos_Guia")
        if col_pf:
            for pf in col_pf.objects:
                ctr = sum((v.co for v in pf.data.vertices), Vector((0, 0, 0))) / max(1, len(pf.data.vertices))
                if "Porca" in pf.name:
                    dx = 22.0 if ctr.x > 0 else -22.0
                    dy = 20.0 if ctr.y > 0 else -20.0
                    pf.location += Vector((dx, dy, 0.0))
                elif "_Inf_" in pf.name:
                    pf.location += Vector((0.0, 0.0, -40.0))
                elif "_Sup_" in pf.name:
                    if "03_reforcada_topo_avancado" in caminho_blend:
                        dx = 36.0 if ctr.x > 0 else -36.0
                        pf.location += Vector((dx, 0.0, 0.0))
                    else:
                        pf.location += Vector((0.0, 0.0, 42.0))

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
        ("Luz_1", (220.0, -240.0, 220.0), 400000.0),
        ("Luz_2", (-240.0, 200.0, 180.0), 260000.0),
        ("Luz_3", (40.0, -40.0, -220.0), 160000.0),
    ]:
        ld = bpy.data.lights.new(ln, "AREA")
        ld.energy = energia
        ld.size = 180.0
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
    os.makedirs(PASTA_STL, exist_ok=True)
    os.makedirs(PASTA_RENDERS, exist_ok=True)

    res_03 = gerar_versao_03_topo_avancado()
    res_04 = gerar_versao_colunas_altas_topo_reto(usar_porca_m4=False)
    res_05 = gerar_versao_colunas_altas_topo_reto(usar_porca_m4=True)
    res_teste = gerar_peca_teste_m4()

    with open(CAMINHO_RELATORIO, "w", encoding="utf-8") as arq:
        json.dump({"versoes": [res_03, res_04, res_05], "peca_teste_m4": res_teste}, arq, indent=2, ensure_ascii=False)
    print(f"[OK] Relatório salvo: {CAMINHO_RELATORIO}")

    b3 = os.path.join(PASTA_BLEND, "03_reforcada_topo_avancado_frente_4_partes.blend")
    b4 = os.path.join(PASTA_BLEND, "04_reforcada_colunas_altas_topo_reto_rosca_m4.blend")
    b5 = os.path.join(PASTA_BLEND, "05_reforcada_colunas_altas_topo_reto_porca_m4.blend")
    bt = os.path.join(PASTA_BLEND, "teste_rosca_m4_5_furos.blend")

    # Vista frontal (-Y) mostrando o topo avançado para frente e base reta sem chanfro Z
    renderizar_vista(b3, "07_v03_topo_avancado_montada.png", (-190.0, -210.0, 120.0), (0.0, -4.0, -2.0), {"01_Gaiola_4_Partes_Montada"}, lente=50.0)
    renderizar_vista(b3, "08_v03_topo_avancado_explodida.png", (-240.0, -245.0, 145.0), (0.0, -4.0, -2.0), {"01_Gaiola_4_Partes_Montada", "03_Parafusos_Guia"}, lente=42.0, explodir=True)

    renderizar_vista(b4, "09_v04_colunas_altas_topo_reto_montada.png", (-190.0, -210.0, 120.0), (0.0, -4.0, -2.0), {"01_Gaiola_4_Partes_Montada"}, lente=50.0)
    renderizar_vista(b4, "10_v04_colunas_altas_mesa_impressao.png", (0.0, -260.0, 335.0), (0.0, 0.0, 5.0), {"02_Mesa_Impressao_Deitada"}, lente=34.0)

    renderizar_vista(b5, "11_v05_colunas_altas_porca_m4_explodida.png", (-240.0, -245.0, 145.0), (0.0, -4.0, -2.0), {"01_Gaiola_4_Partes_Montada", "03_Parafusos_Guia"}, lente=42.0, explodir=True)

    # Close-up nítido da peça de calibração M4
    renderizar_vista(bt, "12_teste_rosca_m4_5_furos.png", (0.0, -85.0, 110.0), (0.0, 0.0, 8.0), {"01_Peca_Teste_M4"}, lente=40.0)

    print("[CONCLUÍDO] Versões 03, 04, 05, peça de teste M4 e 6 renders gerados com sucesso!")


if __name__ == "__main__":
    main()
