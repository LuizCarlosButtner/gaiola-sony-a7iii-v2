"""Divide o STL original CAGE+v2.stl em 4 partes imprimíveis deitadas (2 versões).

Gera a partir da malha original validada do usuário:
  1. 01_original_mesma_espessura_4_partes — exatamente a mesma espessura original (6,0 mm).
  2. 02_reforcada_mais_grossa_4_partes    — paredes externas reforçadas (+2,5 mm nas colunas,
     +2,2 mm na base e tampa), preservando 100% da cavidade interna original da Sony A7 III/IV.

Cada versão é dividida em:
  - Base_Inferior (com a aba frontal anti-giro original preservada)
  - Coluna_Grip (-X, deita plana na face externa para imprimir sem suportes)
  - Coluna_Portas (+X, deita plana na face externa para imprimir sem suportes)
  - Tampa_Superior (vira de ponta-cabeça apoiando o topo plano em Z=0)

Juntas mecânicas (sem colidir com nenhum furo original do STL):
  - Inferiores (Z = -46,5 mm): espiga retangular de alinhamento + 2 parafusos verticais por coluna
    (M3 na versão original; M4 na versão reforçada), escareados por baixo da base.
  - Superiores (Z = +27,0 a +32,0 mm): junta sobreposta meia-madeira (degrau macho/fêmea)
    travada por 2 parafusos horizontais M3 por coluna, com face externa totalmente rente.

Execução:
  /usr/local/bin/blender -b --python /Users/luizcarlospereira/programas/blender/gaiola_v2/base_original_dividida/scripts/dividir_cage_original.py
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
CAMINHO_RELATORIO = os.path.join(DIRETORIO_SAIDA, "relatorio_validacao.json")

# Planos de corte validados por raio-X no CAGE+v2.stl (zero furos ou janelas atingidos)
Z_CORTE_INF = -46.5
Z_CORTE_SUP_BASE = 27.0
Z_CORTE_SUP_TOPO = 32.0
Z_PARAFUSO_SUP = 29.5
FOLGA_ENCAIXE = 0.25
FOLGA_MEIA_MADEIRA = 0.20

# Limites originais conhecidos do CAGE+v2.stl
X_ORIG_ESQ_EXT = -71.0
X_ORIG_ESQ_INT = -65.0
X_ORIG_DIR_INT = 66.0
X_ORIG_DIR_EXT = 72.0
Z_ORIG_BASE_INF = -54.3
Z_ORIG_TOPO_SUP = 48.0

CONFIGURACOES_VERSOES = [
    {
        "identificador": "01_original_mesma_espessura_4_partes",
        "descricao": "CAGE+v2 original com a mesma espessura (6,0 mm), dividido em 4 partes imprimíveis deitadas",
        "reforco_x": 0.0,
        "reforco_z": 0.0,
        "parafuso_inf_nome": "M3×16 mm Allen DIN 912",
        "inf_passante": 3.3,
        "inf_escareado": 6.0,
        "inf_prof_esc": 3.2,
        "inf_piloto": 2.6,
        "inf_prof_piloto": 11.0,
        "parafuso_sup_nome": "M3×6 mm Allen DIN 912",
        "sup_passante": 3.3,
        "sup_escareado": 5.8,
        "sup_prof_esc": 1.8,
        "sup_piloto": 2.6,
        "espiga_larg_x": 2.4,
    },
    {
        "identificador": "02_reforcada_mais_grossa_4_partes",
        "descricao": "CAGE+v2 reforçada (+2,5 mm nas colunas -> 8,5 mm; +2,2 mm base/tampa), mesma cavidade interna, 4 partes",
        "reforco_x": 2.5,
        "reforco_z": 2.2,
        "parafuso_inf_nome": "M4×18 mm Allen DIN 912",
        "inf_passante": 4.3,
        "inf_escareado": 7.4,
        "inf_prof_esc": 4.0,
        "inf_piloto": 3.5,
        "inf_prof_piloto": 12.0,
        "parafuso_sup_nome": "M3×8 mm Allen DIN 912",
        "sup_passante": 3.3,
        "sup_escareado": 6.0,
        "sup_prof_esc": 2.4,
        "sup_piloto": 2.6,
        "espiga_larg_x": 3.6,
    },
]


def configurar_cena_mm():
    """Reinicia a cena do Blender em milímetros (1 BU = 1 mm)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    cena = bpy.context.scene
    cena.unit_settings.system = "METRIC"
    cena.unit_settings.scale_length = 0.001
    cena.unit_settings.length_unit = "MILLIMETERS"
    return cena


def criar_colecao(nome, cena, oculta_viewport=False, oculta_render=False):
    """Cria coleção vinculada à cena principal."""
    colecao = bpy.data.collections.new(nome)
    cena.collection.children.link(colecao)
    colecao.hide_viewport = oculta_viewport
    colecao.hide_render = oculta_render
    return colecao


def mover_para_colecao(objeto, colecao_destino):
    """Move objeto para a coleção destino."""
    for col in list(objeto.users_collection):
        col.objects.unlink(objeto)
    colecao_destino.objects.link(objeto)


def criar_material_pbr(nome, cor_rgba, metalico=0.65, rugosidade=0.38):
    """Cria material PBR usando busca por tipo BSDF_PRINCIPLED."""
    mat = bpy.data.materials.new(name=nome)
    mat.use_nodes = True
    principled = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    principled.inputs["Base Color"].default_value = cor_rgba
    principled.inputs["Metallic"].default_value = metalico
    principled.inputs["Roughness"].default_value = rugosidade
    mat.diffuse_color = cor_rgba
    return mat


def aplicar_material(objeto, material):
    """Aplica material único ao objeto."""
    objeto.data.materials.clear()
    objeto.data.materials.append(material)


def criar_caixa(nome, x_min, x_max, y_min, y_max, z_min, z_max):
    """Cria paralelepípedo sólido fechado com normais para fora."""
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


def criar_cilindro(nome, centro, diametro, comprimento, eixo="Z", segmentos=28):
    """Cria cilindro orientado nos eixos X, Y ou Z centrado em `centro`."""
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
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    malha = bpy.data.meshes.new(nome)
    bm.to_mesh(malha)
    bm.free()
    obj = bpy.data.objects.new(nome, malha)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def remover_objeto(objeto):
    """Remove objeto e libera sua malha órfã."""
    malha = objeto.data if objeto.type == "MESH" else None
    bpy.data.objects.remove(objeto, do_unlink=True)
    if malha is not None and malha.users == 0:
        bpy.data.meshes.remove(malha)


def duplicar_objeto(objeto, novo_nome):
    """Duplica objeto e sua malha."""
    copia = objeto.copy()
    copia.data = objeto.data.copy()
    copia.name = novo_nome
    bpy.context.scene.collection.objects.link(copia)
    return copia


def contar_nao_manifold(objeto):
    """Retorna total de arestas não-manifold e abertas."""
    bm = bmesh.new()
    bm.from_mesh(objeto.data)
    ruins = sum(1 for a in bm.edges if (not a.is_manifold) or a.is_boundary)
    bm.free()
    return ruins


def validar_malha(objeto):
    """Audita estanqueidade, triângulos, volume e dimensões em mm."""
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
    """Aplica booleano com solver MANIFOLD e fallback automático para EXACT."""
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


def importar_e_preparar_original(reforco_x, reforco_z):
    """Importa CAGE+v2.stl e aplica reforço externo mantendo a cavidade interna 100% intacta."""
    bpy.ops.wm.stl_import(filepath=CAMINHO_STL_ORIGINAL)
    obj = bpy.context.active_object
    obj.name = "Gaiola_Original_Base"

    if reforco_x > 0.0 or reforco_z > 0.0:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        for v in bm.verts:
            if v.co.x <= (X_ORIG_ESQ_EXT + 0.5):
                v.co.x -= reforco_x
            elif v.co.x >= (X_ORIG_DIR_EXT - 0.5):
                v.co.x += reforco_x
            if v.co.z <= (Z_ORIG_BASE_INF + 0.5):
                v.co.z -= reforco_z
            elif v.co.z >= (Z_ORIG_TOPO_SUP - 0.5):
                v.co.z += reforco_z
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()

    return obj


def construir_mascara_parte(nome, caixas_unir):
    """Constrói sólido booleano de recorte a partir da união de caixas."""
    mascara = criar_caixa(f"{nome}_0", *caixas_unir[0])
    for idx, dims in enumerate(caixas_unir[1:], start=1):
        cx = criar_caixa(f"{nome}_{idx}", *dims)
        aplicar_booleano(mascara, cx, operacao="UNION")
    return mascara


def apoiar_em_z_zero(objeto, cx_alvo, cy_alvo):
    """Posiciona a peça plana exatamente sobre Z=0 no centro XY desejado."""
    bpy.context.view_layer.update()
    coords = [objeto.matrix_world @ Vector(c) for c in objeto.bound_box]
    min_x, max_x = min(v.x for v in coords), max(v.x for v in coords)
    min_y, max_y = min(v.y for v in coords), max(v.y for v in coords)
    min_z = min(v.z for v in coords)
    objeto.location.x += cx_alvo - (min_x + max_x) / 2.0
    objeto.location.y += cy_alvo - (min_y + max_y) / 2.0
    objeto.location.z -= min_z
    bpy.ops.object.select_all(action="DESELECT")
    objeto.select_set(True)
    bpy.context.view_layer.objects.active = objeto
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


def exportar_stl_mm(objetos, caminho):
    """Exporta STL binário em escala exata 1:1 (mm) e valida dimensões no arquivo."""
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objetos:
        obj.select_set(True)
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
        mn = [1e12, 1e12, 1e12]
        mx = [-1e12, -1e12, -1e12]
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


def gerar_versao(cfg):
    """Divide o STL original em 4 partes, aplica juntas mecânicas, valida e exporta."""
    ident = cfg["identificador"]
    rx = cfg["reforco_x"]
    rz = cfg["reforco_z"]
    print(f"\n=== Gerando: {ident} ===")

    cena = configurar_cena_mm()
    col_montada = criar_colecao("01_Gaiola_4_Partes_Montada", cena)
    col_mesa = criar_colecao("02_Mesa_Impressao_Deitada", cena)
    col_ferragens = criar_colecao("03_Parafusos_Guia", cena)

    mat_base = criar_material_pbr("Material_Base", (0.14, 0.16, 0.19, 1.0))
    mat_col_e = criar_material_pbr("Material_Coluna_Grip", (0.17, 0.20, 0.24, 1.0))
    mat_col_d = criar_material_pbr("Material_Coluna_Portas", (0.17, 0.20, 0.24, 1.0))
    mat_tampa = criar_material_pbr("Material_Tampa", (0.14, 0.16, 0.19, 1.0))
    mat_parafuso = criar_material_pbr("Material_Parafuso_Inox", (0.85, 0.87, 0.90, 1.0), metalico=0.95, rugosidade=0.22)

    original = importar_e_preparar_original(rx, rz)

    # Coordenadas das paredes já considerando eventual reforço externo
    x_esq_ext = X_ORIG_ESQ_EXT - rx
    x_esq_int = X_ORIG_ESQ_INT
    x_esq_meio = (x_esq_ext + x_esq_int) / 2.0

    x_dir_int = X_ORIG_DIR_INT
    x_dir_ext = X_ORIG_DIR_EXT + rx
    x_dir_meio = (x_dir_int + x_dir_ext) / 2.0

    z_base_inf = Z_ORIG_BASE_INF - rz

    # 1. BASE INFERIOR: toda região Z <= Z_CORTE_INF + miolo central (-62..+63) até Z = -38 para manter a aba frontal anti-giro intacta!
    base = duplicar_objeto(original, "Base_Inferior")
    mascara_base = construir_mascara_parte(
        "Mascara_Base",
        [
            (-90.0, 90.0, -50.0, 50.0, -70.0, Z_CORTE_INF),
            (-62.0, 63.0, -50.0, 50.0, Z_CORTE_INF - 1.0, -38.0),
        ],
    )
    aplicar_booleano(base, mascara_base, operacao="INTERSECT")

    # 2. COLUNA GRIP (-X): Z ∈ [Z_CORTE_INF, Z_CORTE_SUP_BASE] + aba externa da junta meia-madeira [Z_CORTE_SUP_BASE, Z_CORTE_SUP_TOPO]
    col_grip = duplicar_objeto(original, "Coluna_Grip")
    mascara_grip = construir_mascara_parte(
        "Mascara_Grip",
        [
            (-90.0, -61.0, -50.0, 50.0, Z_CORTE_INF, Z_CORTE_SUP_BASE),
            (-90.0, x_esq_meio, -50.0, 50.0, Z_CORTE_SUP_BASE - 0.5, Z_CORTE_SUP_TOPO),
        ],
    )
    aplicar_booleano(col_grip, mascara_grip, operacao="INTERSECT")

    # 3. COLUNA PORTAS (+X): Z ∈ [Z_CORTE_INF, Z_CORTE_SUP_BASE] + aba externa da junta meia-madeira [Z_CORTE_SUP_BASE, Z_CORTE_SUP_TOPO]
    col_portas = duplicar_objeto(original, "Coluna_Portas")
    mascara_portas = construir_mascara_parte(
        "Mascara_Portas",
        [
            (62.0, 90.0, -50.0, 50.0, Z_CORTE_INF, Z_CORTE_SUP_BASE),
            (x_dir_meio, 90.0, -50.0, 50.0, Z_CORTE_SUP_BASE - 0.5, Z_CORTE_SUP_TOPO),
        ],
    )
    aplicar_booleano(col_portas, mascara_portas, operacao="INTERSECT")

    # 4. TAMPA SUPERIOR: Z >= Z_CORTE_SUP_TOPO + abas internas da meia-madeira [Z_CORTE_SUP_BASE, Z_CORTE_SUP_TOPO] com folga
    tampa = duplicar_objeto(original, "Tampa_Superior")
    mascara_tampa = construir_mascara_parte(
        "Mascara_Tampa",
        [
            (-90.0, 90.0, -50.0, 50.0, Z_CORTE_SUP_TOPO + FOLGA_MEIA_MADEIRA, 70.0),
            (x_esq_meio + FOLGA_MEIA_MADEIRA, x_dir_meio - FOLGA_MEIA_MADEIRA, -50.0, 50.0, Z_CORTE_SUP_BASE, Z_CORTE_SUP_TOPO + 1.0),
        ],
    )
    aplicar_booleano(tampa, mascara_tampa, operacao="INTERSECT")

    remover_objeto(original)

    # --- JUNTAS INFERIORES (espigas de alinhamento + 4 parafusos verticais por baixo da base) ---
    esp_lx = cfg["espiga_larg_x"] / 2.0
    espigas_spec = [
        ("Esq", col_grip, x_esq_meio, -14.5, 2.5),
        ("Dir", col_portas, x_dir_meio, 3.0, 4.0),
    ]
    for rotulo, col_obj, cx, cy, ly in espigas_spec:
        espiga = criar_caixa(
            f"Espiga_Inf_{rotulo}",
            cx - esp_lx,
            cx + esp_lx,
            cy - ly,
            cy + ly,
            Z_CORTE_INF - 0.6,
            Z_CORTE_INF + 1.8,
        )
        aplicar_booleano(base, espiga, operacao="UNION")

        cavidade = criar_caixa(
            f"Cavidade_Inf_{rotulo}",
            cx - esp_lx - FOLGA_ENCAIXE,
            cx + esp_lx + FOLGA_ENCAIXE,
            cy - ly - FOLGA_ENCAIXE,
            cy + ly + FOLGA_ENCAIXE,
            Z_CORTE_INF - 0.5,
            Z_CORTE_INF + 2.2,
        )
        aplicar_booleano(col_obj, cavidade, operacao="DIFFERENCE")

    parafusos_inf = [
        ("Grip_1", col_grip, x_esq_meio, -20.0),
        ("Grip_2", col_grip, x_esq_meio, -0.5),
        ("Portas_1", col_portas, x_dir_meio, -11.5),
        ("Portas_2", col_portas, x_dir_meio, 27.5),
    ]
    objetos_parafusos = []
    for rotulo, col_obj, px, py in parafusos_inf:
        # Furo passante + escareado na Base_Inferior
        passante = criar_cilindro(
            f"Corte_Pass_Inf_{rotulo}",
            (px, py, (z_base_inf + Z_CORTE_INF) / 2.0),
            cfg["inf_passante"],
            (Z_CORTE_INF - z_base_inf) + 2.0,
            eixo="Z",
        )
        escareado = criar_cilindro(
            f"Corte_Esc_Inf_{rotulo}",
            (px, py, z_base_inf + (cfg["inf_prof_esc"] - 1.0) / 2.0),
            cfg["inf_escareado"],
            cfg["inf_prof_esc"] + 1.0,
            eixo="Z",
        )
        aplicar_booleano(base, passante, operacao="DIFFERENCE")
        aplicar_booleano(base, escareado, operacao="DIFFERENCE")

        # Furo piloto de rosca direta na coluna
        piloto = criar_cilindro(
            f"Corte_Pil_Inf_{rotulo}",
            (px, py, Z_CORTE_INF + (cfg["inf_prof_piloto"] - 1.0) / 2.0),
            cfg["inf_piloto"],
            cfg["inf_prof_piloto"] + 1.0,
            eixo="Z",
        )
        aplicar_booleano(col_obj, piloto, operacao="DIFFERENCE")

        # Parafuso guia visual
        haste = criar_cilindro(
            f"Guia_Parafuso_Inf_{rotulo}",
            (px, py, z_base_inf + cfg["inf_prof_esc"] + 7.0),
            cfg["inf_passante"] - 0.3,
            14.0,
            eixo="Z",
            segmentos=16,
        )
        cabeca = criar_cilindro(
            f"Guia_Cabeca_Inf_{rotulo}",
            (px, py, z_base_inf + cfg["inf_prof_esc"] / 2.0),
            cfg["inf_escareado"] - 0.6,
            cfg["inf_prof_esc"] - 0.4,
            eixo="Z",
            segmentos=20,
        )
        objetos_parafusos.extend([haste, cabeca])

    # --- JUNTAS SUPERIORES (4 parafusos horizontais M3 travando a meia-madeira em Z = 29,5) ---
    parafusos_sup = [
        ("Grip_1", col_grip, -1.0, x_esq_ext, x_esq_meio, x_esq_int, 2.5),
        ("Grip_2", col_grip, -1.0, x_esq_ext, x_esq_meio, x_esq_int, 13.5),
        ("Portas_1", col_portas, 1.0, x_dir_ext, x_dir_meio, x_dir_int, -8.0),
        ("Portas_2", col_portas, 1.0, x_dir_ext, x_dir_meio, x_dir_int, 16.0),
    ]
    for rotulo, col_obj, sinal_ext, x_ext, x_meio, x_int, py in parafusos_sup:
        # Passante + escareado raso na aba externa da coluna
        passante_s = criar_cilindro(
            f"Corte_Pass_Sup_{rotulo}",
            ((x_ext + x_meio) / 2.0, py, Z_PARAFUSO_SUP),
            cfg["sup_passante"],
            abs(x_ext - x_meio) + 2.0,
            eixo="X",
        )
        x_esc_centro = x_ext - sinal_ext * ((cfg["sup_prof_esc"] - 1.0) / 2.0)
        escareado_s = criar_cilindro(
            f"Corte_Esc_Sup_{rotulo}",
            (x_esc_centro, py, Z_PARAFUSO_SUP),
            cfg["sup_escareado"],
            cfg["sup_prof_esc"] + 1.0,
            eixo="X",
        )
        aplicar_booleano(col_obj, passante_s, operacao="DIFFERENCE")
        aplicar_booleano(col_obj, escareado_s, operacao="DIFFERENCE")

        # Furo piloto na aba interna da Tampa_Superior
        piloto_s = criar_cilindro(
            f"Corte_Pil_Sup_{rotulo}",
            ((x_meio + x_int) / 2.0, py, Z_PARAFUSO_SUP),
            cfg["sup_piloto"],
            abs(x_int - x_meio) + 2.0,
            eixo="X",
        )
        aplicar_booleano(tampa, piloto_s, operacao="DIFFERENCE")

        # Parafuso guia visual
        comp_visual = abs(x_ext - x_int) - 0.6
        haste_s = criar_cilindro(
            f"Guia_Parafuso_Sup_{rotulo}",
            ((x_ext + x_int) / 2.0, py, Z_PARAFUSO_SUP),
            cfg["sup_passante"] - 0.3,
            comp_visual,
            eixo="X",
            segmentos=16,
        )
        cabeca_s = criar_cilindro(
            f"Guia_Cabeca_Sup_{rotulo}",
            (x_ext - sinal_ext * (cfg["sup_prof_esc"] / 2.0), py, Z_PARAFUSO_SUP),
            cfg["sup_escareado"] - 0.5,
            cfg["sup_prof_esc"] - 0.3,
            eixo="X",
            segmentos=20,
        )
        objetos_parafusos.extend([haste_s, cabeca_s])

    pecas = [base, col_grip, col_portas, tampa]
    materiais_pecas = [mat_base, mat_col_e, mat_col_d, mat_tampa]
    for p, m in zip(pecas, materiais_pecas):
        mover_para_colecao(p, col_montada)
        aplicar_material(p, m)

    for pf in objetos_parafusos:
        mover_para_colecao(pf, col_ferragens)
        aplicar_material(pf, mat_parafuso)

    # Validação estrita de estanqueidade das 4 peças
    relatorio_pecas = []
    for p in pecas:
        info = validar_malha(p)
        relatorio_pecas.append(info)
        print(
            f"  [MALHA] {info['nome']}: estanque={info['estanque']} | "
            f"nao_manifold={info['arestas_nao_manifold']} | abertas={info['arestas_abertas']} | "
            f"vol={info['volume_cm3']} cm³ | dims={info['dimensoes_mm']} mm"
        )
        if not info["estanque"]:
            raise RuntimeError(f"Malha não estanque em {ident}/{info['nome']}: {info}")

    # Cópias planas na coleção 02_Mesa_Impressao_Deitada (prontas para imprimir sem suportes)
    orientacoes_impressao = {
        "Base_Inferior": (0.0, -52.0, (0.0, 0.0, 0.0)),
        "Tampa_Superior": (0.0, 52.0, (math.pi, 0.0, 0.0)),  # Topo plano Z=+48 apoiado em Z=0!
        "Coluna_Grip": (-122.0, 0.0, (0.0, math.pi / 2.0, 0.0)),  # Face externa -X em Z=0!
        "Coluna_Portas": (122.0, 0.0, (0.0, -math.pi / 2.0, 0.0)),  # Face externa +X em Z=0!
    }
    copias_impressao = []
    for p, m in zip(pecas, materiais_pecas):
        copia = duplicar_objeto(p, f"{p.name}_Impressao")
        mover_para_colecao(copia, col_mesa)
        aplicar_material(copia, m)
        cx, cy, rot = orientacoes_impressao[p.name]
        copia.rotation_euler = rot
        apoiar_em_z_zero(copia, cx, cy)
        copias_impressao.append(copia)

    # Exportar STLs individuais (orientados planos) + conjunto montado
    pasta_stl_v = os.path.join(PASTA_STL, ident)
    os.makedirs(pasta_stl_v, exist_ok=True)
    mapa_stl = {
        "Base_Inferior_Impressao": "base_inferior.stl",
        "Coluna_Grip_Impressao": "coluna_grip.stl",
        "Coluna_Portas_Impressao": "coluna_portas.stl",
        "Tampa_Superior_Impressao": "tampa_superior.stl",
    }
    stls_info = {}
    for c in copias_impressao:
        nome_arq = mapa_stl[c.name]
        stls_info[nome_arq] = exportar_stl_mm([c], os.path.join(pasta_stl_v, nome_arq))

    # Exporta conjunto montado (posicionado com a base em Z=0 para abrir bonito no visualizador STL)
    copias_mont = []
    for p in pecas:
        cm = duplicar_objeto(p, f"{p.name}_TempMont")
        cm.location.z -= z_base_inf
        copias_mont.append(cm)
    stls_info["conjunto_montado.stl"] = exportar_stl_mm(copias_mont, os.path.join(pasta_stl_v, "conjunto_montado.stl"))
    for cm in copias_mont:
        remover_objeto(cm)

    # Salvar .blend organizado
    col_mesa.hide_viewport = True
    col_mesa.hide_render = True
    col_ferragens.hide_viewport = True
    col_ferragens.hide_render = True

    os.makedirs(PASTA_BLEND, exist_ok=True)
    caminho_blend = os.path.join(PASTA_BLEND, f"{ident}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=caminho_blend)

    return {
        "identificador": ident,
        "descricao": cfg["descricao"],
        "ferragens": f"Inferior: 4× {cfg['parafuso_inf_nome']} | Superior: 4× {cfg['parafuso_sup_nome']}",
        "arquivo_blend": f"base_original_dividida/modelos_blend/{ident}.blend",
        "pecas": relatorio_pecas,
        "stls": stls_info,
    }


def renderizar_vista(caminho_blend, nome_png, pos_cam, alvo, visiveis, lente=48.0, explodir=False):
    """Renderiza imagem PNG de verificação em Cycles CPU."""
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
                if "_Inf_" in pf.name:
                    pf.location += Vector((0.0, 0.0, -38.0))
                elif "_Sup_Grip" in pf.name:
                    pf.location += Vector((-36.0, 0.0, 0.0))
                elif "_Sup_Portas" in pf.name:
                    pf.location += Vector((36.0, 0.0, 0.0))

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
        ("Luz_1", (220.0, 240.0, 200.0), 380000.0),
        ("Luz_2", (-240.0, -200.0, 160.0), 260000.0),
        ("Luz_3", (40.0, 20.0, -240.0), 160000.0),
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

    relatorio = []
    for cfg in CONFIGURACOES_VERSOES:
        relatorio.append(gerar_versao(cfg))

    with open(CAMINHO_RELATORIO, "w", encoding="utf-8") as arq:
        json.dump({"versoes": relatorio}, arq, indent=2, ensure_ascii=False)
    print(f"[OK] Relatório salvo: {CAMINHO_RELATORIO}")

    b1 = os.path.join(PASTA_BLEND, "01_original_mesma_espessura_4_partes.blend")
    b2 = os.path.join(PASTA_BLEND, "02_reforcada_mais_grossa_4_partes.blend")

    renderizar_vista(b1, "01_original_montada_iso.png", (200.0, 195.0, 130.0), (0.0, 0.0, -4.0), {"01_Gaiola_4_Partes_Montada"}, lente=50.0)
    renderizar_vista(b1, "02_original_explodida_4_partes.png", (250.0, 235.0, 145.0), (0.0, 0.0, -4.0), {"01_Gaiola_4_Partes_Montada", "03_Parafusos_Guia"}, lente=42.0, explodir=True)
    renderizar_vista(b1, "03_original_mesa_impressao.png", (0.0, -250.0, 330.0), (0.0, 0.0, 5.0), {"02_Mesa_Impressao_Deitada"}, lente=34.0)

    renderizar_vista(b2, "04_reforcada_montada_iso.png", (200.0, 195.0, 130.0), (0.0, 0.0, -4.0), {"01_Gaiola_4_Partes_Montada"}, lente=50.0)
    renderizar_vista(b2, "05_reforcada_explodida_4_partes.png", (250.0, 235.0, 145.0), (0.0, 0.0, -4.0), {"01_Gaiola_4_Partes_Montada", "03_Parafusos_Guia"}, lente=42.0, explodir=True)
    renderizar_vista(b2, "06_reforcada_mesa_impressao.png", (0.0, -250.0, 330.0), (0.0, 0.0, 5.0), {"02_Mesa_Impressao_Deitada"}, lente=34.0)

    print("[CONCLUÍDO] Ambas as versões baseadas no CAGE+v2.stl e os 6 renders foram gerados!")


if __name__ == "__main__":
    main()
