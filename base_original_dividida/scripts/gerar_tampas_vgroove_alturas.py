"""Gera as 4 variações de altura do V-groove (10%, 20%, 30%, 40%) nas duas versões (fina 6,0 mm e grossa 8,2 mm).

Todas partem da malha uniforme ORIG_01 com Cold Shoe preenchido, 15 furos com rosca
helicoidal ISO M5x0,8 (4 esq + 5 centro + 6 dir 3+3), base 100% reta em Z = 0 sem chanfros
e renderizam 6 vistas de inspeção.

Execução:
  /usr/local/bin/blender -b --python-exit-code 1 --python /Users/luizcarlospereira/programas/blender/gaiola_v2/base_original_dividida/scripts/gerar_tampas_vgroove_alturas.py
"""

import json
import os
import shutil
import sys
import bpy
from mathutils import Vector

DIRETORIO_SCRIPTS = os.path.dirname(os.path.abspath(__file__))
if DIRETORIO_SCRIPTS not in sys.path:
    sys.path.insert(0, DIRETORIO_SCRIPTS)

import gerar_tampa_vgroove as vg

PERCENTUAIS = [10, 15, 20, 30, 40]
CAMINHO_RELATORIO = os.path.join(vg.DIRETORIO_SAIDA, "relatorio_tampas_vgroove_alturas.json")

VERSOES_ALTURAS = [
    {
        "pasta": "01_original_mesma_espessura_4_partes",
        "prefixo": "tampa_vgroove_fina",
        "espessura_mm": vg.ESPESSURA_ORIGINAL_MM,
        "reforcar": False,
        "percentual_escolhido": 15,
    },
    {
        "pasta": "02_reforcada_mais_grossa_4_partes",
        "prefixo": "tampa_vgroove_grossa",
        "espessura_mm": vg.ESPESSURA_REFORCADA_MM,
        "reforcar": True,
        "percentual_escolhido": 20,
    },
]


def limpar_stls_vgroove_antigos(pasta_destino):
    """Remove STLs com nomenclatura antiga dentro de vgroove_alturas para evitar duplicatas."""
    if not os.path.isdir(pasta_destino):
        return
    for nome in os.listdir(pasta_destino):
        if nome.endswith(".stl") and (
            nome.startswith("tampa_vgroove_original_")
            or nome.startswith("tampa_vgroove_reforcada_")
            or nome.startswith("tampa_vgroove_fina_")
            or nome.startswith("tampa_vgroove_grossa_")
        ):
            os.remove(os.path.join(pasta_destino, nome))


def gerar_variacao_percentual(cfg_versao, percentual):
    """Gera uma variação da tampa (fina ou grossa) com dobradiça = percentual%."""
    esp_base = cfg_versao["espessura_mm"]
    esp_dobradica = round(esp_base * (percentual / 100.0), 2)
    texto_esp = f"{esp_dobradica:.2f}".replace(".", "_")
    sufixo = "_ESCOLHIDA" if percentual == cfg_versao["percentual_escolhido"] else ""
    nome_arquivo = f"{cfg_versao['prefixo']}_{percentual}pct_{texto_esp}mm{sufixo}.stl"
    pasta_destino = os.path.join(vg.PASTA_STL, cfg_versao["pasta"], "vgroove_alturas")
    os.makedirs(pasta_destino, exist_ok=True)
    caminho_stl = os.path.join(pasta_destino, nome_arquivo)

    print(f"\n=== Gerando {cfg_versao['prefixo']} {percentual}% -> dobradiça {esp_dobradica:.2f} mm ===")
    vg.configurar_cena_mm()
    tampa = vg.construir_tampa_plana_vgroove(
        esp_dobradica_mm=esp_dobradica,
        reforcar_para_8_2mm=cfg_versao["reforcar"],
        nome_objeto=f"{cfg_versao['prefixo']}_{percentual}pct",
    )

    mat = vg.criar_material_pbr("Material_Tampa_VGroove", (0.16, 0.19, 0.23, 1.0))
    tampa.data.materials.clear()
    tampa.data.materials.append(mat)

    info_malha = vg.validar_malha(tampa)
    irreg = vg.validar_planicidade_base(tampa)
    print(
        f"  [MALHA] {info_malha['nome']}: estanque={info_malha['estanque']} | "
        f"nm={info_malha['arestas_nao_manifold']} | ab={info_malha['arestas_abertas']} | "
        f"vol={info_malha['volume_cm3']} cm³ | dims={info_malha['dimensoes_mm']} mm | degraus={irreg}"
    )
    if not info_malha["estanque"] or irreg:
        raise RuntimeError(f"Falha na variação {cfg_versao['prefixo']} {percentual}%: malha={info_malha}, degraus={irreg}")

    info_stl = vg.exportar_stl_mm(tampa, caminho_stl)
    return {
        "versao": cfg_versao["pasta"],
        "espessura_tampa_mm": esp_base,
        "percentual": percentual,
        "espessura_dobradica_mm": esp_dobradica,
        "angulo_v_esquerdo_graus": vg.ANGULO_ESQ_GRAUS,
        "angulo_v_direito_graus": vg.ANGULO_DIR_GRAUS,
        "arquivo_stl": os.path.relpath(caminho_stl, vg.DIRETORIO_SAIDA),
        "malha": info_malha,
        "stl": info_stl,
    }


def renderizar_inspecao_stl(caminho_stl, nome_png, pos_cam, alvo, lente=50.0):
    """Renderiza vista Cycles CPU diretamente do arquivo STL exportado para inspeção fiel."""
    cena = vg.configurar_cena_mm()
    bpy.ops.wm.stl_import(filepath=caminho_stl)
    obj = bpy.context.active_object
    mat = vg.criar_material_pbr("Material_Inspecao", (0.17, 0.20, 0.24, 1.0), metalico=0.45, rugosidade=0.35)
    obj.data.materials.append(mat)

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
    fundo.inputs["Color"].default_value = (0.80, 0.82, 0.85, 1.0)
    fundo.inputs["Strength"].default_value = 0.90

    alvo_v = Vector(alvo)
    for ln, pos, energia in [
        ("Luz_1", (160.0, -160.0, 180.0), 320000.0),
        ("Luz_2", (-160.0, 180.0, 160.0), 220000.0),
        ("Luz_3", (20.0, -80.0, -180.0), 180000.0),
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

    caminho_png = os.path.join(vg.PASTA_RENDERS, nome_png)
    cena.render.filepath = caminho_png
    bpy.ops.render.render(write_still=True)
    print(f"[RENDER] {caminho_png}")


def montar_kits_prontos():
    """Organiza os dois kits completos prontos para imprimir em 00_KITS_PRONTOS_PARA_IMPRIMIR."""
    pasta_kits = os.path.join(vg.PASTA_STL, "00_KITS_PRONTOS_PARA_IMPRIMIR")
    if os.path.isdir(pasta_kits):
        shutil.rmtree(pasta_kits)

    pasta_fina_src = os.path.join(vg.PASTA_STL, "01_original_mesma_espessura_4_partes")
    pasta_grossa_src = os.path.join(vg.PASTA_STL, "02_reforcada_mais_grossa_4_partes")

    kit_fino = os.path.join(pasta_kits, "01_GAIOLA_FINA_6mm_VGROOVE_15pct")
    kit_grosso = os.path.join(pasta_kits, "02_GAIOLA_GROSSA_8_2mm_VGROOVE_20pct")
    os.makedirs(kit_fino, exist_ok=True)
    os.makedirs(kit_grosso, exist_ok=True)

    copias = [
        (
            os.path.join(pasta_fina_src, "base_inferior.stl"),
            os.path.join(kit_fino, "01_base_inferior_fina.stl"),
        ),
        (
            os.path.join(pasta_fina_src, "coluna_grip.stl"),
            os.path.join(kit_fino, "02_coluna_esquerda_grip_fina.stl"),
        ),
        (
            os.path.join(pasta_fina_src, "coluna_portas.stl"),
            os.path.join(kit_fino, "03_coluna_direita_portas_fina.stl"),
        ),
        (
            os.path.join(pasta_fina_src, "vgroove_alturas", "tampa_vgroove_fina_15pct_0_90mm_ESCOLHIDA.stl"),
            os.path.join(kit_fino, "04_tampa_superior_vgroove_15pct_0_90mm_ESCOLHIDA.stl"),
        ),
        (
            os.path.join(pasta_grossa_src, "base_inferior.stl"),
            os.path.join(kit_grosso, "01_base_inferior_grossa.stl"),
        ),
        (
            os.path.join(pasta_grossa_src, "coluna_grip.stl"),
            os.path.join(kit_grosso, "02_coluna_esquerda_grip_grossa.stl"),
        ),
        (
            os.path.join(pasta_grossa_src, "coluna_portas.stl"),
            os.path.join(kit_grosso, "03_coluna_direita_portas_grossa.stl"),
        ),
        (
            os.path.join(pasta_grossa_src, "vgroove_alturas", "tampa_vgroove_grossa_20pct_1_64mm_ESCOLHIDA.stl"),
            os.path.join(kit_grosso, "04_tampa_superior_vgroove_20pct_1_64mm_ESCOLHIDA.stl"),
        ),
        (
            os.path.join(pasta_grossa_src, "vgroove_alturas", "tampa_vgroove_grossa_15pct_1_23mm.stl"),
            os.path.join(kit_grosso, "04b_tampa_superior_vgroove_15pct_1_23mm_alternativa.stl"),
        ),
    ]
    for origem, destino in copias:
        shutil.copy2(origem, destino)
    print(f"[OK] Kits prontos organizados em: {pasta_kits}")


def main():
    os.makedirs(vg.PASTA_RENDERS, exist_ok=True)
    resultados_por_versao = {}
    for cfg in VERSOES_ALTURAS:
        pasta_destino = os.path.join(vg.PASTA_STL, cfg["pasta"], "vgroove_alturas")
        limpar_stls_vgroove_antigos(pasta_destino)
        resultados_por_versao[cfg["pasta"]] = [gerar_variacao_percentual(cfg, p) for p in PERCENTUAIS]

    with open(CAMINHO_RELATORIO, "w", encoding="utf-8") as arq:
        json.dump(
            {"variacoes_por_versao": resultados_por_versao},
            arq,
            indent=2,
            ensure_ascii=False,
        )
    print(f"\n[OK] Relatório salvo em: {CAMINHO_RELATORIO}")

    montar_kits_prontos()

    # Renderiza as 7 vistas obrigatórias (5 da grossa 20% + fundo da fina 15% + close-up da grossa 15%)
    stl_20_grossa = os.path.join(
        vg.PASTA_STL, "02_reforcada_mais_grossa_4_partes", "vgroove_alturas", "tampa_vgroove_grossa_20pct_1_64mm_ESCOLHIDA.stl"
    )
    stl_15_grossa = os.path.join(
        vg.PASTA_STL, "02_reforcada_mais_grossa_4_partes", "vgroove_alturas", "tampa_vgroove_grossa_15pct_1_23mm.stl"
    )
    stl_15_fina = os.path.join(
        vg.PASTA_STL, "01_original_mesma_espessura_4_partes", "vgroove_alturas", "tampa_vgroove_fina_15pct_0_90mm_ESCOLHIDA.stl"
    )
    renderizar_inspecao_stl(stl_20_grossa, "13_tampa_vgroove_reforcada_elevacao_xz.png", (0.0, -180.0, 6.0), (0.0, 52.0, 5.0), lente=52.0)
    renderizar_inspecao_stl(stl_20_grossa, "14_tampa_vgroove_reforcada_fundo.png", (20.0, -50.0, -170.0), (0.0, 52.0, 4.0), lente=42.0)
    renderizar_inspecao_stl(stl_20_grossa, "15_tampa_vgroove_closeup_esquerdo.png", (-40.0, -45.0, 48.0), (-40.0, 42.0, 4.0), lente=65.0)
    renderizar_inspecao_stl(stl_20_grossa, "16_tampa_vgroove_closeup_direito.png", (37.6, -35.0, 48.0), (37.6, 54.0, 4.0), lente=65.0)
    renderizar_inspecao_stl(stl_20_grossa, "17_tampa_vgroove_topo_geral_15_roscas_m5.png", (10.0, -35.0, 175.0), (0.0, 50.0, 4.0), lente=42.0)
    renderizar_inspecao_stl(stl_15_fina, "18_tampa_vgroove_original_fina_fundo.png", (20.0, -50.0, -170.0), (0.0, 52.0, 3.0), lente=42.0)
    renderizar_inspecao_stl(stl_15_grossa, "19_tampa_vgroove_grossa_15pct_closeup_direito.png", (37.6, -35.0, 48.0), (37.6, 54.0, 4.0), lente=65.0)
    print("[CONCLUÍDO] Tampas V-groove (fina 6,0 mm e grossa 8,2 mm), kits prontos e 7 renders gerados com sucesso!")


if __name__ == "__main__":
    main()
