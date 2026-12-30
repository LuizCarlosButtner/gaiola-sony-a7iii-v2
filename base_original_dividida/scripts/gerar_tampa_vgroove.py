"""Gera tampas superiores planificadas com V-groove limpo, base 100% sem chanfro e 15 roscas M5.

Parte SEMPRE da malha uniforme `01_original_mesma_espessura_4_partes/tampa_superior.stl`
(6,00 mm de espessura uniforme, sem rampa/degrau), corta pelos planos bissetores exatos
dos dois vincos (zero sobreposição), planifica as duas abas em Z = 0, preenche os vincos
e o alojamento do cold shoe com material sólido, remove todos os chanfros da face inferior
(Z = 0 em 90° para evitar warp no PETG mantendo o chanfro superior), aplica reforço
uniforme opcional (8,20 mm), abre 15 furos com rosca helicoidal ISO M5x0,8 modelada
(4 na aba esquerda, 5 no centro incluindo o furo central frontal e 6 simétricos 3+3 na
aba direita) e corta os dois sulcos em V com os ângulos exatos (20,9° e 21,7°).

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
from mathutils.bvhtree import BVHTree

DIRETORIO_SCRIPTS = os.path.dirname(os.path.abspath(__file__))
DIRETORIO_SAIDA = os.path.dirname(DIRETORIO_SCRIPTS)
PASTA_BLEND = os.path.join(DIRETORIO_SAIDA, "modelos_blend")
PASTA_STL = os.path.join(DIRETORIO_SAIDA, "stls")
PASTA_RENDERS = os.path.join(DIRETORIO_SAIDA, "renders")
CAMINHO_RELATORIO = os.path.join(DIRETORIO_SAIDA, "relatorio_tampa_vgroove.json")

STL_ORIGEM_UNIFORME = os.path.join(
    PASTA_STL, "01_original_mesma_espessura_4_partes", "tampa_superior.stl"
)

# Parâmetros exatos dos vincos e chanfro inferior medidos em ORIG_01
ANGULO_ESQ_GRAUS = 20.9
ANGULO_DIR_GRAUS = 21.7
X_DOBRA_ESQ = -40.00
X_DOBRA_DIR = 37.60
ESPESSURA_ORIGINAL_MM = 6.00
ESPESSURA_REFORCADA_MM = 8.20
ALTURA_CORTE_CHANFRO_BASE_MM = 0.85

# Especificação da rosca interna helicoidal ISO M5x0,8 (idêntica à do CAGE+v2.stl original)
PASSO_ROSCA_M5_MM = 0.80
RAIO_MENOR_ROSCA_M5_MM = 2.115   # Ø4,23 mm (crista interna da rosca)
RAIO_MAIOR_ROSCA_M5_MM = 2.560   # Ø5,12 mm (raiz externa da rosca)
SEGMENTOS_ROSCA_M5 = 24
PERFIL_ROSCA_M5 = (
    (0.00, RAIO_MAIOR_ROSCA_M5_MM),
    (0.08, RAIO_MAIOR_ROSCA_M5_MM),
    (0.40, RAIO_MENOR_ROSCA_M5_MM),
    (0.68, RAIO_MENOR_ROSCA_M5_MM),
)

# Todos os 14 furos originais a tampar antes de reabrir as 15 roscas M5 contínuas
FUROS_ORIGINAIS_TAMPAR = [
    # 4 furos originais da aba esquerda
    (-62.48, 35.48, 6.2),
    (-62.48, 44.48, 6.2),
    (-47.48, 35.48, 6.2),
    (-47.48, 44.48, 6.2),
    # 5 furos originais do centro (4 M5 + 1 furo 1/4"-20 central frontal)
    (0.65, 63.75, 6.2),
    (0.65, 74.25, 6.2),
    (11.65, 69.25, 7.8),
    (22.65, 63.75, 6.2),
    (22.65, 74.25, 6.2),
    # 5 furos originais da aba direita (serão substituídos por 6 simétricos 3+3)
    (44.28, 45.26, 6.2),
    (44.28, 54.26, 6.2),
    (54.28, 54.08, 8.0),
    (64.28, 45.26, 6.2),
    (64.28, 54.26, 6.2),
]

# Posições finais dos 15 furos com rosca helicoidal M5 (4 esquerda + 5 centro + 6 direita 3+3)
FUROS_FINAIS_ROSCA_M5 = [
    # Aba esquerda (4 furos M5)
    (-62.48, 35.48),
    (-62.48, 44.48),
    (-47.48, 35.48),
    (-47.48, 44.48),
    # Ponte central (5 furos M5 — incluindo o furo central frontal)
    (0.65, 63.75),
    (0.65, 74.25),
    (11.65, 69.00),
    (22.65, 63.75),
    (22.65, 74.25),
    # Aba direita preenchida sem cold shoe: 6 furos M5 simétricos (3 à esquerda + 3 à direita, sem furo do meio)
    (45.00, 31.00),
    (45.00, 43.00),
    (45.00, 55.00),
    (63.00, 31.00),
    (63.00, 43.00),
    (63.00, 55.00),
]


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
    """Verifica por raycast vertical que toda a face de apoio na mesa está rente a Z=0 sem rampa."""
    bm = bmesh.new()
    bm.from_mesh(objeto.data)
    bvh = BVHTree.FromBMesh(bm)
    faixas_irregulares = []
    # Amostra pontos sobre toda a projeção XY da peça (-64..+64) e verifica o primeiro impacto vindo de Z=-10
    for x in range(-64, 65, 4):
        zs_hit = []
        for y in range(26, 78, 4):
            local, _normal, _idx, _dist = bvh.ray_cast(Vector((float(x), float(y), -10.0)), Vector((0.0, 0.0, 1.0)))
            if local is not None:
                zs_hit.append(local.z)
        if zs_hit and min(zs_hit) > 0.15:
            faixas_irregulares.append((x, round(min(zs_hit), 2)))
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


def _construir_bmesh_rosca_m5(z_min, z_max):
    """Constrói um macho helicoidal ISO M5x0,8 (mão direita) fechado e 100% estanque em (0, 0)."""
    bm = bmesh.new()
    n_seg = SEGMENTOS_ROSCA_M5
    n_perfil = len(PERFIL_ROSCA_M5)
    z_inicio = z_min - 2.4
    z_fim = z_max + 2.4
    n_voltas = int(math.ceil((z_fim - z_inicio) / PASSO_ROSCA_M5_MM)) + 2
    total_linhas = n_voltas * n_perfil

    grade = []
    for i in range(total_linhas):
        volta = i // n_perfil
        frac_s, raio = PERFIL_ROSCA_M5[i % n_perfil]
        linha = []
        for j in range(n_seg):
            ang = 2.0 * math.pi * j / n_seg
            z_v = z_inicio + (volta + frac_s + (j / float(n_seg))) * PASSO_ROSCA_M5_MM
            linha.append(bm.verts.new((raio * math.cos(ang), raio * math.sin(ang), z_v)))
        grade.append(linha)

    for i in range(total_linhas - n_perfil - 1):
        for j in range(n_seg - 1):
            bm.faces.new((grade[i][j], grade[i][j + 1], grade[i + 1][j + 1], grade[i + 1][j]))
        bm.faces.new(
            (grade[i][n_seg - 1], grade[i + n_perfil][0], grade[i + n_perfil + 1][0], grade[i + 1][n_seg - 1])
        )

    # Aparar com planos horizontais exatos e tampar cada extremidade isoladamente (sólido estanque)
    geom_inf = list(bm.verts) + list(bm.edges) + list(bm.faces)
    res_inf = bmesh.ops.bisect_plane(
        bm,
        geom=geom_inf,
        dist=1e-5,
        plane_co=(0.0, 0.0, z_min),
        plane_no=(0.0, 0.0, 1.0),
        use_snap_center=False,
        clear_outer=False,
        clear_inner=True,
    )
    arestas_inf = [g for g in res_inf["geom_cut"] if isinstance(g, bmesh.types.BMEdge)]
    if arestas_inf:
        bmesh.ops.contextual_create(bm, geom=arestas_inf)

    geom_sup = list(bm.verts) + list(bm.edges) + list(bm.faces)
    res_sup = bmesh.ops.bisect_plane(
        bm,
        geom=geom_sup,
        dist=1e-5,
        plane_co=(0.0, 0.0, z_max),
        plane_no=(0.0, 0.0, 1.0),
        use_snap_center=False,
        clear_outer=True,
        clear_inner=False,
    )
    arestas_sup = [g for g in res_sup["geom_cut"] if isinstance(g, bmesh.types.BMEdge)]
    if arestas_sup:
        bmesh.ops.contextual_create(bm, geom=arestas_sup)

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    tampas = [f for f in bm.faces if len(f.verts) > 4]
    if tampas:
        bmesh.ops.triangulate(bm, faces=tampas)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _criar_conjunto_roscas_m5(nome, posicoes_xy, z_min, z_max):
    """Cria objeto único contendo todos os machos helicoidais ISO M5x0,8 nas posições XY."""
    bm_modelo = _construir_bmesh_rosca_m5(z_min, z_max)
    malha_modelo = bpy.data.meshes.new(f"{nome}_Modelo_Temp")
    bm_modelo.to_mesh(malha_modelo)
    bm_modelo.free()

    bm_total = bmesh.new()
    for cx, cy in posicoes_xy:
        bm_temp = bmesh.new()
        bm_temp.from_mesh(malha_modelo)
        bmesh.ops.translate(bm_temp, verts=bm_temp.verts, vec=Vector((cx, cy, 0.0)))
        malha_temp = bpy.data.meshes.new(f"{nome}_Inst_Temp")
        bm_temp.to_mesh(malha_temp)
        bm_temp.free()
        bm_total.from_mesh(malha_temp)
        bpy.data.meshes.remove(malha_temp)

    bpy.data.meshes.remove(malha_modelo)
    bmesh.ops.recalc_face_normals(bm_total, faces=bm_total.faces)
    malha = bpy.data.meshes.new(nome)
    bm_total.to_mesh(malha)
    bm_total.free()
    obj = bpy.data.objects.new(nome, malha)
    bpy.context.scene.collection.objects.link(obj)
    if contar_nao_manifold(obj) > 0:
        raise RuntimeError(f"Ferramenta de roscas M5 não-manifold ({contar_nao_manifold(obj)} arestas)")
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
    """Constrói tampa plana com base 90° sem chanfro, sem cold shoe, 15 roscas M5 e V-groove limpo."""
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

    # 4. Pontes sólidas limpas nos dois vincos + preenchimento sólido do alojamento do Cold Shoe
    ponte_esq = criar_caixa("Ponte_Vinco_Esq", X_DOBRA_ESQ - 2.8, X_DOBRA_ESQ + 2.8, 29.55, 52.10, -0.2, ESPESSURA_ORIGINAL_MM)
    ponte_dir = criar_caixa("Ponte_Vinco_Dir", X_DOBRA_DIR - 2.2, X_DOBRA_DIR + 2.4, 24.02, 62.60, -0.2, ESPESSURA_ORIGINAL_MM)
    preenchimento_cold_shoe = criar_caixa("Preenchimento_Cold_Shoe", 39.50, 67.50, 24.02, 43.80, -0.2, 5.00)

    aplicar_booleano(centro, aba_esq, "UNION")
    aplicar_booleano(centro, aba_dir, "UNION")
    aplicar_booleano(centro, ponte_esq, "UNION")
    aplicar_booleano(centro, ponte_dir, "UNION")
    aplicar_booleano(centro, preenchimento_cold_shoe, "UNION")

    # 5. Tampa os 14 furos originais em lote único antes de remover o chanfro da base e reforçar
    bm_tampoes = bmesh.new()
    altura_tampao = ESPESSURA_ORIGINAL_MM + 0.2
    for fx, fy, diam_tampao in FUROS_ORIGINAIS_TAMPAR:
        bm_cil = bmesh.new()
        bmesh.ops.create_cone(
            bm_cil,
            cap_ends=True,
            cap_tris=False,
            segments=32,
            radius1=diam_tampao / 2.0,
            radius2=diam_tampao / 2.0,
            depth=altura_tampao,
        )
        bmesh.ops.translate(bm_cil, verts=bm_cil.verts, vec=Vector((fx, fy, (ESPESSURA_ORIGINAL_MM - 0.2) / 2.0)))
        malha_cil = bpy.data.meshes.new("Tampao_Temp")
        bm_cil.to_mesh(malha_cil)
        bm_cil.free()
        bm_tampoes.from_mesh(malha_cil)
        bpy.data.meshes.remove(malha_cil)
    bmesh.ops.recalc_face_normals(bm_tampoes, faces=bm_tampoes.faces)
    malha_tampoes = bpy.data.meshes.new("Tampoes_Furos_Originais")
    bm_tampoes.to_mesh(malha_tampoes)
    bm_tampoes.free()
    obj_tampoes = bpy.data.objects.new("Tampoes_Furos_Originais", malha_tampoes)
    bpy.context.scene.collection.objects.link(obj_tampoes)
    aplicar_booleano(centro, obj_tampoes, "UNION")

    # 6. Remove 100% dos chanfros que tocam a mesa (Z < 0,85 mm) -> todas as quinas da base ficam em 90° vivos
    corte_chanfro = criar_caixa(
        "Corte_Remove_Chanfro_Base", -150.0, 150.0, -150.0, 150.0, -20.0, ALTURA_CORTE_CHANFRO_BASE_MM
    )
    aplicar_booleano(centro, corte_chanfro, "DIFFERENCE")

    # Abaixa a peça para apoiar exatamente em Z = 0,00 mm e restaura a altura exata (6,00 ou 8,20 mm)
    # mantendo o chanfro superior e os 4 furos M3 das pontas sem nenhuma distorção
    z_topo_alvo = ESPESSURA_REFORCADA_MM if reforcar_para_8_2mm else ESPESSURA_ORIGINAL_MM
    delta_restauracao_z = ALTURA_CORTE_CHANFRO_BASE_MM + (z_topo_alvo - ESPESSURA_ORIGINAL_MM)
    bm = bmesh.new()
    bm.from_mesh(centro.data)
    bmesh.ops.translate(bm, verts=bm.verts, vec=Vector((0.0, 0.0, -ALTURA_CORTE_CHANFRO_BASE_MM)))
    for v in bm.verts:
        if v.co.z >= 2.20:
            v.co.z += delta_restauracao_z
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(centro.data)
    bm.free()
    centro.data.update()

    # Garante base inferior absolutamente nivelada em Z = 0,00 mm
    corte_piso = criar_caixa("Corte_Nivelamento_Mesa", -150.0, 150.0, -150.0, 150.0, -20.0, 0.0)
    aplicar_booleano(centro, corte_piso, "DIFFERENCE")

    # 7. Abre todos os 15 furos com rosca helicoidal ISO M5x0,8 contínua de Z=0 até o topo
    roscas_m5 = _criar_conjunto_roscas_m5(
        "Conjunto_15_Roscas_M5", FUROS_FINAIS_ROSCA_M5, -1.2, z_topo_alvo + 1.2
    )
    aplicar_booleano(centro, roscas_m5, "DIFFERENCE")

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
        gerar_uma_tampa_padrao("01_original_mesma_espessura_4_partes", "01_tampa_plana_vgroove_original.blend", 0.90, False),
        gerar_uma_tampa_padrao("02_reforcada_mais_grossa_4_partes", "02_tampa_plana_vgroove_reforcada.blend", 1.64, True),
    ]
    with open(CAMINHO_RELATORIO, "w", encoding="utf-8") as arq:
        json.dump({"tampas_vgroove": resultados}, arq, indent=2, ensure_ascii=False)
    print(f"\n[OK] Relatório salvo: {CAMINHO_RELATORIO}")


if __name__ == "__main__":
    main()
