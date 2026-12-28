"""Gera todas as 10 versões (.blend e .stl), valida malhas e renderiza vistas de inspeção.

Execução via CLI headless do Blender 4.5 LTS:
  /usr/local/bin/blender -b --python /Users/luizcarlospereira/programas/blender/gaiola_v2/scripts/gerar_versoes.py
"""

import json
import math
import os
import struct
import sys

import bpy
from mathutils import Vector

DIRETORIO_SCRIPTS = os.path.dirname(os.path.abspath(__file__))
DIRETORIO_PROJETO = os.path.dirname(DIRETORIO_SCRIPTS)
if DIRETORIO_SCRIPTS not in sys.path:
    sys.path.insert(0, DIRETORIO_SCRIPTS)

import parametros_gaiola as par
import geometria_base as geo

PASTA_BLEND = os.path.join(DIRETORIO_PROJETO, "modelos_blend")
PASTA_STL = os.path.join(DIRETORIO_PROJETO, "stls")
PASTA_RENDERS = os.path.join(DIRETORIO_PROJETO, "renders")
CAMINHO_RELATORIO = os.path.join(DIRETORIO_PROJETO, "relatorio_validacao.json")


def criar_material_pbr(nome, cor_rgba, metalico=0.0, rugosidade=0.5, alfa=1.0):
    """Cria material PBR buscando o nó Principled BSDF pelo tipo (independente de idioma)."""
    material = bpy.data.materials.new(name=nome)
    material.use_nodes = True
    nos = material.node_tree.nodes
    principled = next(n for n in nos if n.type == "BSDF_PRINCIPLED")
    principled.inputs["Base Color"].default_value = cor_rgba
    principled.inputs["Metallic"].default_value = metalico
    principled.inputs["Roughness"].default_value = rugosidade
    if "Alpha" in principled.inputs:
        principled.inputs["Alpha"].default_value = alfa
    material.diffuse_color = (cor_rgba[0], cor_rgba[1], cor_rgba[2], alfa)
    return material


def aplicar_material(objeto, material):
    """Atribui um material único ao objeto informado."""
    objeto.data.materials.clear()
    objeto.data.materials.append(material)


def configurar_cena_mm():
    """Reinicia a cena em milímetros (1 BU = 1 mm, scale_length = 0.001)."""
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
    """Move um objeto para a coleção desejada removendo-o das demais."""
    for col in list(objeto.users_collection):
        col.objects.unlink(objeto)
    colecao_destino.objects.link(objeto)


def exportar_stl_mm(objetos, caminho_arquivo):
    """Exporta um ou mais objetos selecionados para STL binário em escala 1:1 (mm)."""
    os.makedirs(os.path.dirname(caminho_arquivo), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objetos:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objetos[0]
    # No Blender 4.5.15 LTS, use_scene_unit=False mantém 1 BU = 1 mm no arquivo STL
    bpy.ops.wm.stl_export(
        filepath=caminho_arquivo,
        export_selected_objects=True,
        apply_modifiers=True,
        use_scene_unit=False,
    )
    return medir_stl_binario(caminho_arquivo)


def medir_stl_binario(caminho_arquivo):
    """Lê diretamente o arquivo STL binário para confirmar dimensões e triângulos."""
    with open(caminho_arquivo, "rb") as arq:
        arq.seek(80)
        total_tri = struct.unpack("<I", arq.read(4))[0]
        minimos = [1e12, 1e12, 1e12]
        maximos = [-1e12, -1e12, -1e12]
        for _ in range(total_tri):
            dados = struct.unpack("<12fH", arq.read(50))
            for v in range(3):
                for eixo in range(3):
                    val = dados[3 + v * 3 + eixo]
                    if val < minimos[eixo]:
                        minimos[eixo] = val
                    if val > maximos[eixo]:
                        maximos[eixo] = val
    dims = [round(maximos[i] - minimos[i], 2) for i in range(3)]
    tamanho_kb = round(os.path.getsize(caminho_arquivo) / 1024.0, 1)
    return {"triangulos": total_tri, "dimensoes_mm": dims, "tamanho_kb": tamanho_kb}


def montar_iluminacao_e_camera(cena, pos_camera, alvo, lente_mm=50.0, largura=800, altura=600, amostras=24):
    """Configura render Cycles CPU com iluminação de estúdio de 3 pontos."""
    cena.render.engine = "CYCLES"
    cena.cycles.device = "CPU"
    cena.cycles.samples = amostras
    cena.cycles.use_denoising = False
    cena.render.resolution_x = largura
    cena.render.resolution_y = altura
    cena.render.resolution_percentage = 100
    cena.render.image_settings.file_format = "PNG"

    # Fundo claro de estúdio para máximo contraste com o alumínio anodizado preto
    mundo = bpy.data.worlds.new("Mundo_Estudio")
    cena.world = mundo
    mundo.use_nodes = True
    fundo = next(n for n in mundo.node_tree.nodes if n.type == "BACKGROUND")
    fundo.inputs["Color"].default_value = (0.78, 0.80, 0.84, 1.0)
    fundo.inputs["Strength"].default_value = 0.85

    luzes_config = [
        ("Luz_Chave", (220.0, 260.0, 240.0), 400000.0, 180.0, (1.0, 0.98, 0.95)),
        ("Luz_Preenchimento", (-260.0, 180.0, 140.0), 220000.0, 220.0, (0.90, 0.94, 1.0)),
        ("Luz_Contorno", (0.0, -280.0, 220.0), 320000.0, 200.0, (1.0, 1.0, 1.0)),
        ("Luz_Inferior", (40.0, 80.0, -260.0), 180000.0, 220.0, (0.96, 0.97, 1.0)),
    ]
    alvo_vec = Vector(alvo)
    for nome_luz, pos, energia, tamanho, cor in luzes_config:
        dados_luz = bpy.data.lights.new(name=nome_luz, type="AREA")
        dados_luz.energy = energia
        dados_luz.size = tamanho
        dados_luz.color = cor
        obj_luz = bpy.data.objects.new(name=nome_luz, object_data=dados_luz)
        obj_luz.location = Vector(pos)
        direcao = alvo_vec - obj_luz.location
        obj_luz.rotation_euler = direcao.to_track_quat("-Z", "Y").to_euler()
        cena.collection.objects.link(obj_luz)

    dados_cam = bpy.data.cameras.new(name="Camera_Render")
    dados_cam.lens = lente_mm
    dados_cam.clip_start = 1.0
    dados_cam.clip_end = 5000.0
    obj_cam = bpy.data.objects.new(name="Camera_Render", object_data=dados_cam)
    obj_cam.location = Vector(pos_camera)
    direcao_cam = alvo_vec - obj_cam.location
    obj_cam.rotation_euler = direcao_cam.to_track_quat("-Z", "Y").to_euler()
    cena.collection.objects.link(obj_cam)
    cena.camera = obj_cam


def renderizar_arquivo(caminho_blend, nome_png, pos_camera, alvo, visiveis, lente_mm=50.0, explodir=False):
    """Abre um arquivo .blend salvo, ajusta visibilidade/explosão e salva render PNG."""
    bpy.ops.wm.open_mainfile(filepath=caminho_blend)
    cena = bpy.context.scene

    for col in cena.collection.children:
        ativa = col.name in visiveis
        col.hide_viewport = not ativa
        col.hide_render = not ativa

    # Deixa a gaiola com cinza grafite levemente mais claro só no render para enxergar furos/escareados
    mat_gaiola = bpy.data.materials.get("Aluminio_Anodizado_Preto")
    if mat_gaiola:
        principled = next(n for n in mat_gaiola.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        principled.inputs["Base Color"].default_value = (0.14, 0.15, 0.17, 1.0)
        principled.inputs["Metallic"].default_value = 0.72
        principled.inputs["Roughness"].default_value = 0.38

    if explodir:
        deslocamentos = {
            "Base_Inferior": (0.0, 0.0, -28.0),
            "Tampa_Superior": (0.0, 0.0, 28.0),
            "Coluna_Esquerda_Portas": (-24.0, 0.0, 0.0),
            "Coluna_Direita_Grip": (24.0, 0.0, 0.0),
        }
        for nome_obj, delta in deslocamentos.items():
            obj = bpy.data.objects.get(nome_obj)
            if obj:
                obj.location += Vector(delta)
        # Afasta ligeiramente as ferragens para mostrar alinhamento
        col_ferr = bpy.data.collections.get("04_Ferragens_Guia")
        if col_ferr:
            for obj in col_ferr.objects:
                centro_malha = sum((v.co for v in obj.data.vertices), Vector((0.0, 0.0, 0.0))) / max(1, len(obj.data.vertices))
                if "_Inf_" in obj.name:
                    if "Porca" in obj.name:
                        desloc_x = 24.0 if centro_malha.x > 0 else -24.0
                        desloc_y = 22.0 if centro_malha.y > 0 else -22.0
                        obj.location += Vector((desloc_x, desloc_y, 0.0))
                    else:
                        obj.location += Vector((0.0, 0.0, -44.0))
                elif "_Sup_" in obj.name:
                    if "Porca" in obj.name:
                        desloc_x = 24.0 if centro_malha.x > 0 else -24.0
                        desloc_y = 22.0 if centro_malha.y > 0 else -22.0
                        obj.location += Vector((desloc_x, desloc_y, 0.0))
                    else:
                        obj.location += Vector((0.0, 0.0, 44.0))
                elif "1_4" in obj.name:
                    obj.location += Vector((0.0, 0.0, -44.0))

    montar_iluminacao_e_camera(cena, pos_camera, alvo, lente_mm=lente_mm)
    caminho_png = os.path.join(PASTA_RENDERS, nome_png)
    cena.render.filepath = caminho_png
    bpy.ops.render.render(write_still=True)
    print(f"[RENDER] Salvo: {caminho_png}")


def gerar_uma_versao(espec_versao):
    """Constrói, valida, salva .blend e exporta STLs de uma versão da gaiola."""
    identificador = espec_versao["identificador"]
    modo_inteirico = espec_versao["modo_inteirico"]
    com_furos = espec_versao["com_furos"]
    tipo_junta = espec_versao["tipo_junta"]

    print(f"\n=== Gerando versão: {identificador} ===")
    cena = configurar_cena_mm()

    col_montada = criar_colecao("01_Gaiola_Montada", cena, oculta_viewport=False, oculta_render=False)
    col_mesa = criar_colecao("02_Mesa_Impressao", cena, oculta_viewport=False, oculta_render=False)
    col_camera = criar_colecao("03_Camera_Referencia_A7III", cena, oculta_viewport=False, oculta_render=False)
    col_ferragens = criar_colecao("04_Ferragens_Guia", cena, oculta_viewport=False, oculta_render=False)

    mat_gaiola = criar_material_pbr("Aluminio_Anodizado_Preto", (0.04, 0.045, 0.055, 1.0), metalico=0.85, rugosidade=0.35)
    mat_camera = criar_material_pbr("Camera_Sony_Referencia", (0.28, 0.45, 0.68, 1.0), metalico=0.1, rugosidade=0.65, alfa=0.45)
    mat_ferragem = criar_material_pbr("Aco_Inox_Ferragens", (0.82, 0.84, 0.88, 1.0), metalico=0.95, rugosidade=0.22)
    mat_porca = criar_material_pbr("Latao_Porcas", (0.86, 0.66, 0.25, 1.0), metalico=0.95, rugosidade=0.26)

    if modo_inteirico:
        peca = geo.construir_gaiola_inteirica(com_furos=com_furos)
        mover_para_colecao(peca, col_montada)
        pecas_montadas = [peca]
    else:
        base = geo.construir_base_inferior(com_furos=com_furos, tipo_junta=tipo_junta, modo_inteirico=False)
        col_esq = geo.construir_coluna_esquerda(com_furos=com_furos, tipo_junta=tipo_junta, modo_inteirico=False)
        col_dir = geo.construir_coluna_direita(com_furos=com_furos, tipo_junta=tipo_junta, modo_inteirico=False)
        tampa = geo.construir_tampa_superior(com_furos=com_furos, tipo_junta=tipo_junta, modo_inteirico=False)
        pecas_montadas = [base, col_esq, col_dir, tampa]
        for p in pecas_montadas:
            mover_para_colecao(p, col_montada)

    for p in pecas_montadas:
        aplicar_material(p, mat_gaiola)

    # Validação estrita de estanqueidade ANTES de salvar/exportar
    relatorio_pecas = []
    for p in pecas_montadas:
        info = geo.validar_malha_estanque(p)
        relatorio_pecas.append(info)
        print(
            f"  [MALHA] {info['nome']}: estanque={info['estanque']} | "
            f"nao_manifold={info['arestas_nao_manifold']} | abertas={info['arestas_abertas']} | "
            f"vol={info['volume_cm3']} cm³ | dims={info['dimensoes_mm']} mm | tris={info['triangulos']}"
        )
        if not info["estanque"]:
            raise RuntimeError(f"Malha não estanque detectada em {identificador}/{info['nome']}: {info}")

    # Câmera de referência Sony A7 III e ferragens guia
    objetos_camera = geo.construir_camera_referencia_a7iii(col_camera)
    for obj in objetos_camera:
        aplicar_material(obj, mat_camera)

    objetos_ferragens = geo.construir_ferragens_guia(tipo_junta, col_ferragens)
    for obj in objetos_ferragens:
        aplicar_material(obj, mat_porca if "Porca" in obj.name else mat_ferragem)

    # Cópias planas na coleção 02_Mesa_Impressao (exportadas como STLs prontos para imprimir)
    copias_mesa = geo.criar_copias_mesa_impressao(pecas_montadas, col_mesa)
    for c in copias_mesa:
        aplicar_material(c, mat_gaiola)

    # Exportação de STLs em escala exata 1:1 (mm)
    pasta_stl_versao = os.path.join(PASTA_STL, identificador)
    os.makedirs(pasta_stl_versao, exist_ok=True)
    stls_exportados = {}

    if modo_inteirico:
        caminho_stl = os.path.join(pasta_stl_versao, "gaiola_inteirica.stl")
        stls_exportados["gaiola_inteirica.stl"] = exportar_stl_mm(pecas_montadas, caminho_stl)
    else:
        mapa_nomes_stl = {
            "Base_Inferior_Impressao": "base_inferior.stl",
            "Coluna_Esquerda_Portas_Impressao": "coluna_esquerda_portas.stl",
            "Coluna_Direita_Grip_Impressao": "coluna_direita_grip.stl",
            "Tampa_Superior_Impressao": "tampa_superior.stl",
        }
        for copia in copias_mesa:
            nome_arq = mapa_nomes_stl[copia.name]
            caminho_stl = os.path.join(pasta_stl_versao, nome_arq)
            stls_exportados[nome_arq] = exportar_stl_mm([copia], caminho_stl)

        caminho_ref = os.path.join(pasta_stl_versao, "conjunto_montado_referencia.stl")
        stls_exportados["conjunto_montado_referencia.stl"] = exportar_stl_mm(pecas_montadas, caminho_ref)

    # Oculta mesa e ferragens por padrão ao abrir no Blender (visíveis com 1 clique no Outliner)
    col_mesa.hide_viewport = True
    col_mesa.hide_render = True
    col_ferragens.hide_viewport = True
    col_ferragens.hide_render = True
    col_camera.hide_render = True

    os.makedirs(PASTA_BLEND, exist_ok=True)
    caminho_blend = os.path.join(PASTA_BLEND, f"{identificador}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=caminho_blend)
    tamanho_blend_kb = round(os.path.getsize(caminho_blend) / 1024.0, 1)

    return {
        "identificador": identificador,
        "descricao": espec_versao["descricao"],
        "modo_inteirico": modo_inteirico,
        "com_furos": com_furos,
        "tipo_junta": tipo_junta,
        "ferragens": par.ESPECIFICACOES_JUNTA[tipo_junta]["ferragens_necessarias"] if tipo_junta else "Apenas parafuso inferior 1/4\"-20",
        "arquivo_blend": f"modelos_blend/{identificador}.blend",
        "tamanho_blend_kb": tamanho_blend_kb,
        "pecas": relatorio_pecas,
        "stls": stls_exportados,
    }


def main():
    os.makedirs(PASTA_BLEND, exist_ok=True)
    os.makedirs(PASTA_STL, exist_ok=True)
    os.makedirs(PASTA_RENDERS, exist_ok=True)

    resultados = []
    for espec in par.LISTA_VERSOES:
        resultados.append(gerar_uma_versao(espec))

    with open(CAMINHO_RELATORIO, "w", encoding="utf-8") as arq:
        json.dump({"versoes": resultados}, arq, indent=2, ensure_ascii=False)
    print(f"\n[OK] Relatório salvo em: {CAMINHO_RELATORIO}")

    # Renderiza as 8 imagens de verificação visual
    blend_v01 = os.path.join(PASTA_BLEND, "01_inteirica_com_furos.blend")
    blend_v02 = os.path.join(PASTA_BLEND, "02_inteirica_sem_furos.blend")
    blend_v05 = os.path.join(PASTA_BLEND, "05_modular_m4_porca_sextavada_com_furos.blend")

    renderizar_arquivo(
        blend_v01,
        "01_iso_com_furos_montada.png",
        pos_camera=(220.0, 210.0, 175.0),
        alvo=(0.0, 5.0, 52.0),
        visiveis={"01_Gaiola_Montada"},
        lente_mm=52.0,
    )
    renderizar_arquivo(
        blend_v02,
        "02_iso_sem_furos_montada.png",
        pos_camera=(220.0, 210.0, 175.0),
        alvo=(0.0, 5.0, 52.0),
        visiveis={"01_Gaiola_Montada"},
        lente_mm=52.0,
    )
    renderizar_arquivo(
        blend_v01,
        "03_frente_com_camera_a7iii.png",
        pos_camera=(120.0, 290.0, 120.0),
        alvo=(0.0, 5.0, 52.0),
        visiveis={"01_Gaiola_Montada", "03_Camera_Referencia_A7III"},
        lente_mm=50.0,
    )
    renderizar_arquivo(
        blend_v01,
        "04_lateral_grip_com_furos.png",
        pos_camera=(290.0, 15.0, 58.0),
        alvo=(0.0, 5.0, 54.0),
        visiveis={"01_Gaiola_Montada"},
        lente_mm=55.0,
    )
    renderizar_arquivo(
        blend_v01,
        "05_lateral_portas_com_furos.png",
        pos_camera=(-290.0, 15.0, 58.0),
        alvo=(0.0, 5.0, 54.0),
        visiveis={"01_Gaiola_Montada"},
        lente_mm=55.0,
    )
    renderizar_arquivo(
        blend_v01,
        "06_fundo_parafuso_1_4_e_bateria.png",
        pos_camera=(55.0, -75.0, -245.0),
        alvo=(0.0, 8.0, 10.0),
        visiveis={"01_Gaiola_Montada"},
        lente_mm=50.0,
    )
    renderizar_arquivo(
        blend_v05,
        "07_explodida_4_partes_m4_porca.png",
        pos_camera=(265.0, 260.0, 185.0),
        alvo=(0.0, 5.0, 52.0),
        visiveis={"01_Gaiola_Montada", "04_Ferragens_Guia"},
        lente_mm=42.0,
        explodir=True,
    )
    renderizar_arquivo(
        blend_v05,
        "08_mesa_impressao_4_partes.png",
        pos_camera=(0.0, -260.0, 340.0),
        alvo=(0.0, 0.0, 5.0),
        visiveis={"02_Mesa_Impressao"},
        lente_mm=34.0,
    )
    print("\n[CONCLUÍDO] Todas as 10 versões e 8 renders foram gerados com sucesso!")


if __name__ == "__main__":
    main()
