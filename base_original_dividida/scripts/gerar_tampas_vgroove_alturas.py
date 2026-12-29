"""Gera 4 variações da tampa superior reforçada com V-groove variando a altura da dobradiça.

As 4 variações correspondem a 10%, 20%, 30% e 40% da espessura central da tampa
reforçada (8,2 mm), permitindo aquecer e dobrar sem fragilizar o fundo do V-groove:
  - 10% -> 0,82 mm
  - 20% -> 1,64 mm
  - 30% -> 2,46 mm
  - 40% -> 3,28 mm

Reutiliza exatamente os ângulos medidos na peça original (tampa_superior.stl):
  - Aba esquerda (-X): 20,9° em X = -37,5 mm
  - Aba direita  (+X): 21,7° em X = +35,5 mm

Execução:
  /usr/local/bin/blender -b --python /Users/luizcarlospereira/programas/blender/gaiola_v2/base_original_dividida/scripts/gerar_tampas_vgroove_alturas.py
"""

import json
import os
import sys
import bmesh
import bpy
from mathutils import Vector

DIRETORIO_SCRIPTS = os.path.dirname(os.path.abspath(__file__))
if DIRETORIO_SCRIPTS not in sys.path:
    sys.path.insert(0, DIRETORIO_SCRIPTS)

import gerar_tampa_vgroove as base_vg

VERSAO_BASE = "02_reforcada_mais_grossa_4_partes"
ESPESSURA_CENTRAL_REFORCADA = 8.2
PERCENTUAIS = [10, 20, 30, 40]

PASTA_DESTINO_STL = os.path.join(base_vg.PASTA_STL, VERSAO_BASE, "vgroove_alturas")
CAMINHO_RELATORIO = os.path.join(base_vg.DIRETORIO_SAIDA, "relatorio_tampas_vgroove_alturas.json")


def gerar_variacao_percentual(percentual):
    """Gera uma tampa plana V-groove com dobradiça igual a `percentual`% de 8,2 mm."""
    esp_dobradica = round(ESPESSURA_CENTRAL_REFORCADA * (percentual / 100.0), 2)
    texto_esp = f"{esp_dobradica:.2f}".replace(".", "_")
    nome_arquivo = f"tampa_vgroove_reforcada_{percentual}pct_{texto_esp}mm.stl"
    caminho_stl = os.path.join(PASTA_DESTINO_STL, nome_arquivo)

    print(f"\n=== Gerando {percentual}% -> dobradiça {esp_dobradica:.2f} mm ===")
    base_vg.configurar_cena_mm()

    stl_entrada = os.path.join(base_vg.PASTA_STL, VERSAO_BASE, "tampa_superior.stl")
    bpy.ops.wm.stl_import(filepath=stl_entrada)
    orig = bpy.context.active_object
    orig.name = "Tampa_Original_Temp"

    # Recorta e planifica os 3 trechos preservando 100% da largura em Y
    centro = base_vg.duplicar_objeto(orig, f"Tampa_VGroove_{percentual}pct")
    base_vg.aplicar_booleano(
        centro,
        base_vg.criar_caixa("Masc_Centro", base_vg.X_DOBRA_ESQ - 0.5, base_vg.X_DOBRA_DIR + 0.5, -150.0, 150.0, -20.0, 60.0),
        "INTERSECT",
    )

    aba_esq = base_vg.duplicar_objeto(orig, "Aba_Esq_Temp")
    base_vg.aplicar_booleano(
        aba_esq,
        base_vg.criar_caixa("Masc_Esq", -120.0, base_vg.X_DOBRA_ESQ + 0.8, -150.0, 150.0, -20.0, 60.0),
        "INTERSECT",
    )
    base_vg.rotacionar_em_torno_eixo_y(aba_esq, base_vg.X_DOBRA_ESQ, 0.0, -base_vg.ANGULO_ESQ_GRAUS)

    aba_dir = base_vg.duplicar_objeto(orig, "Aba_Dir_Temp")
    base_vg.aplicar_booleano(
        aba_dir,
        base_vg.criar_caixa("Masc_Dir", base_vg.X_DOBRA_DIR - 0.8, 120.0, -150.0, 150.0, -20.0, 60.0),
        "INTERSECT",
    )
    base_vg.rotacionar_em_torno_eixo_y(aba_dir, base_vg.X_DOBRA_DIR, 0.0, base_vg.ANGULO_DIR_GRAUS)

    base_vg.remover_objeto(orig)

    for parte in (centro, aba_esq, aba_dir):
        bm = bmesh.new()
        bm.from_mesh(parte.data)
        z_min = min(v.co.z for v in bm.verts)
        if abs(z_min) > 1e-4:
            bmesh.ops.translate(bm, verts=bm.verts, vec=Vector((0.0, 0.0, -z_min)))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(parte.data)
        bm.free()
        parte.data.update()

    base_vg.aplicar_booleano(centro, aba_esq, "UNION")
    base_vg.aplicar_booleano(centro, aba_dir, "UNION")

    # Corta os dois V-grooves partindo de Z = esp_dobradica com os ângulos exatos medidos
    v_esq = base_vg.criar_prisma_v_groove(
        "Corte_V_Esq", base_vg.X_DOBRA_ESQ, esp_dobradica, base_vg.ANGULO_ESQ_GRAUS, 22.0, y_min=-150.0, y_max=150.0
    )
    v_dir = base_vg.criar_prisma_v_groove(
        "Corte_V_Dir", base_vg.X_DOBRA_DIR, esp_dobradica, base_vg.ANGULO_DIR_GRAUS, 22.0, y_min=-150.0, y_max=150.0
    )
    base_vg.aplicar_booleano(centro, v_esq, "DIFFERENCE")
    base_vg.aplicar_booleano(centro, v_dir, "DIFFERENCE")

    bm = bmesh.new()
    bm.from_mesh(centro.data)
    z_min_final = min(v.co.z for v in bm.verts)
    bmesh.ops.translate(bm, verts=bm.verts, vec=Vector((0.0, 0.0, -z_min_final)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(centro.data)
    bm.free()
    centro.data.update()

    info_malha = base_vg.validar_malha(centro)
    print(
        f"  [MALHA] {info_malha['nome']}: estanque={info_malha['estanque']} | "
        f"nm={info_malha['arestas_nao_manifold']} | ab={info_malha['arestas_abertas']} | "
        f"vol={info_malha['volume_cm3']} cm³ | dims={info_malha['dimensoes_mm']} mm"
    )
    if not info_malha["estanque"]:
        raise RuntimeError(f"Malha não estanque na variação {percentual}%: {info_malha}")

    info_stl = base_vg.exportar_stl_mm(centro, caminho_stl)
    return {
        "percentual": percentual,
        "espessura_dobradica_mm": esp_dobradica,
        "angulo_v_esquerdo_graus": base_vg.ANGULO_ESQ_GRAUS,
        "angulo_v_direito_graus": base_vg.ANGULO_DIR_GRAUS,
        "arquivo_stl": os.path.relpath(caminho_stl, base_vg.DIRETORIO_SAIDA),
        "malha": info_malha,
        "stl": info_stl,
    }


def main():
    os.makedirs(PASTA_DESTINO_STL, exist_ok=True)
    resultados = [gerar_variacao_percentual(p) for p in PERCENTUAIS]
    with open(CAMINHO_RELATORIO, "w", encoding="utf-8") as arq:
        json.dump(
            {
                "versao_base": VERSAO_BASE,
                "espessura_central_mm": ESPESSURA_CENTRAL_REFORCADA,
                "variacoes": resultados,
            },
            arq,
            indent=2,
            ensure_ascii=False,
        )
    print(f"\n[OK] Relatório salvo em: {CAMINHO_RELATORIO}")
    print("[CONCLUÍDO] As 4 variações de V-groove foram geradas com sucesso!")


if __name__ == "__main__":
    main()
