"""Gera as 4 variações de altura do V-groove (10%, 20%, 30%, 40%) nas duas versões (fina 6,0 mm e grossa 8,2 mm).

Todas partem da malha uniforme ORIG_01 com Cold Shoe preenchido, 15 furos com rosca
helicoidal ISO M5x0,8 (4 esq + 5 centro + 6 dir 3+3), base 100% reta em Z = 0 sem chanfros
e renderizam 6 vistas de inspeção.

Execução:
  /usr/local/bin/blender -b --python-exit-code 1 --python /Users/luizcarlospereira/programas/blender/gaiola_v2/base_original_dividida/scripts/gerar_tampas_vgroove_alturas.py
"""

import json
import os
import sys
import bpy
from mathutils import Vector

DIRETORIO_SCRIPTS = os.path.dirname(os.path.abspath(__file__))
if DIRETORIO_SCRIPTS not in sys.path:
    sys.path.insert(0, DIRETORIO_SCRIPTS)

import gerar_tampa_vgroove as vg

PERCENTUAIS = [10, 20, 30, 40]
CAMINHO_RELATORIO = os.path.join(vg.DIRETORIO_SAIDA, "relatorio_tampas_vgroove_alturas.json")

VERSOES_ALTURAS = [
    {
        "pasta": "01_original_mesma_espessura_4_partes",
        "prefixo": "tampa_vgroove_original",
        "espessura_mm": vg.ESPESSURA_ORIGINAL_MM,
        "reforcar": False,
    },
    {
        "pasta": "02_reforcada_mais_grossa_4_partes",
        "prefixo": "tampa_vgroove_reforcada",
        "espessura_mm": vg.ESPESSURA_REFORCADA_MM,
        "reforcar": True,
    },
]


def gerar_variacao_percentual(cfg_versao, percentual):
    """Gera uma variação da tampa (fina ou reforçada) com dobradiça = percentual%."""
    esp_base = cfg_versao["espessura_mm"]
    esp_dobradica = round(esp_base * (percentual / 100.0), 2)
    texto_esp = f"{esp_dobradica:.2f}".replace(".", "_")
    nome_arquivo = f"{cfg_versao['prefixo']}_{percentual}pct_{texto_esp}mm.stl"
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


def main():
    os.makedirs(vg.PASTA_RENDERS, exist_ok=True)
    resultados_por_versao = {}
    for cfg in VERSOES_ALTURAS:
        resultados_por_versao[cfg["pasta"]] = [gerar_variacao_percentual(cfg, p) for p in PERCENTUAIS]

    with open(CAMINHO_RELATORIO, "w", encoding="utf-8") as arq:
        json.dump(
            {"variacoes_por_versao": resultados_por_versao},
            arq,
            indent=2,
            ensure_ascii=False,
        )
    print(f"\n[OK] Relatório salvo em: {CAMINHO_RELATORIO}")

    # Renderiza as 6 vistas obrigatórias (5 da versão reforçada 20% + fundo da versão original fina 20%)
    stl_20_ref = os.path.join(
        vg.PASTA_STL, "02_reforcada_mais_grossa_4_partes", "vgroove_alturas", "tampa_vgroove_reforcada_20pct_1_64mm.stl"
    )
    stl_20_orig = os.path.join(
        vg.PASTA_STL, "01_original_mesma_espessura_4_partes", "vgroove_alturas", "tampa_vgroove_original_20pct_1_20mm.stl"
    )
    renderizar_inspecao_stl(stl_20_ref, "13_tampa_vgroove_reforcada_elevacao_xz.png", (0.0, -180.0, 6.0), (0.0, 52.0, 5.0), lente=52.0)
    renderizar_inspecao_stl(stl_20_ref, "14_tampa_vgroove_reforcada_fundo.png", (20.0, -50.0, -170.0), (0.0, 52.0, 4.0), lente=42.0)
    renderizar_inspecao_stl(stl_20_ref, "15_tampa_vgroove_closeup_esquerdo.png", (-40.0, -45.0, 48.0), (-40.0, 42.0, 4.0), lente=65.0)
    renderizar_inspecao_stl(stl_20_ref, "16_tampa_vgroove_closeup_direito.png", (37.6, -35.0, 48.0), (37.6, 54.0, 4.0), lente=65.0)
    renderizar_inspecao_stl(stl_20_ref, "17_tampa_vgroove_topo_geral_15_roscas_m5.png", (10.0, -35.0, 175.0), (0.0, 50.0, 4.0), lente=42.0)
    renderizar_inspecao_stl(stl_20_orig, "18_tampa_vgroove_original_fina_fundo.png", (20.0, -50.0, -170.0), (0.0, 52.0, 3.0), lente=42.0)
    print("[CONCLUÍDO] Tampas V-groove (fina 6,0 mm e grossa 8,2 mm) e 6 renders gerados com sucesso!")


if __name__ == "__main__":
    main()
