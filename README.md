# Gaiola 3D Paramétrica para Sony Alpha A7 III (v2)

Modelo 3D paramétrico em **Blender 4.5 LTS** (Python `bpy` + `bmesh`, solver `MANIFOLD`), baseado nas imagens de referência do anúncio (`referencias/anuncio/`) e adaptado para **Sony Alpha A7 III (126,9 × 95,6 × 73,7 mm)** e **Sony Alpha A7 IV (131,3 × 96,4 × 79,8 mm)**.

### Especificações Principais (v2 Esguia)
- **Largura externa nominal:** `146,1 mm` (vão interno `132,5 mm`, colunas esguias de `6,8 mm`).
- **Base inferior (`7,5 mm`):** inclui a **aba frontal anti-giro ("mini sacada")** com recorte curvo abaixo da baioneta da lente, ressalto traseiro, abertura da bateria NP-FZ100 e furo inferior `1/4"-20` rebaixado.
- **Tampa superior (`7,0 mm`):** ponte frontal esguia deixando EVF, hot shoe e dial livres, com sapata fria ISO 518 baixa/integrada nas versões `com_furos`.
- **Porcas sextavadas em colunas finas:** nas versões `porca_sextavada`, cada extremidade da coluna recebe um flange externo discreto apenas na região da junta (`10,0 mm` para M4 / `8,8 mm` para M3), mantendo o corpo central em `6,8 mm` e imprimindo deitado pela face interna plana sem suportes.

Todas as malhas foram validadas com **0 arestas não-manifold**, **0 arestas abertas** e **escala exata 1:1 em milímetros** nos arquivos `.stl` exportados.

## Estrutura do Projeto

- `referencias/anuncio/` — 6 imagens originais do anúncio do AliExpress (`anuncio_01.webp` a `anuncio_06.webp`).
- `referencias/avaliacoes/` — pasta reservada para fotos de avaliações dos compradores (ver nota abaixo).
- `scripts/parametros_gaiola.py` — todas as medidas, folgas, furações e matriz das 10 versões (100% em PT-BR).
- `scripts/geometria_base.py` — construtores paramétricos das 4 partes, câmera de referência, ferragens e booleanos `MANIFOLD`.
- `scripts/gerar_versoes.py` — gera os 10 arquivos `.blend`, todos os `.stl`, `relatorio_validacao.json` e os 8 renders PNG.
- `modelos_blend/` — 1 arquivo `.blend` separado por versão (com 4 coleções organizadas).
- `stls/` — arquivos `.stl` binários prontos para fatiador (1:1 em mm, peças modulares já orientadas planas).
- `renders/` — 8 vistas de inspeção geradas em Cycles CPU.
- `relatorio_validacao.json` — dimensões, triângulos, volumes e status estanque de cada peça e STL.

## Tabela das 10 Versões

| # | Versão (`modelos_blend/*.blend` e `stls/*/`) | Formato | Furos M5 / Handle / Sapata | Fixação / Ferragens Necessárias |
|---|---|---|---|---|
| 01 | `01_inteirica_com_furos` | Peça única | Sim (M5 + handle 3/8"+ARRI + cold shoe) | Apenas parafuso inferior 1/4"-20 |
| 02 | `02_inteirica_sem_furos` | Peça única | Não (limpa) | Apenas parafuso inferior 1/4"-20 |
| 03 | `03_modular_m4_rosca_direta_com_furos` | 4 partes | Sim | 8× parafuso Allen DIN 912 **M4×20 mm** (rosca direta no material) |
| 04 | `04_modular_m4_rosca_direta_sem_furos` | 4 partes | Não (limpa) | 8× parafuso Allen DIN 912 **M4×20 mm** (rosca direta no material) |
| 05 | `05_modular_m4_porca_sextavada_com_furos` | 4 partes | Sim | 8× parafuso Allen DIN 912 **M4×20 mm** + 8× porca sextavada **M4 DIN 934** |
| 06 | `06_modular_m4_porca_sextavada_sem_furos` | 4 partes | Não (limpa) | 8× parafuso Allen DIN 912 **M4×20 mm** + 8× porca sextavada **M4 DIN 934** |
| 07 | `07_modular_m3_rosca_direta_com_furos` | 4 partes | Sim | 8× parafuso Allen DIN 912 **M3×18 mm** (rosca direta no material) |
| 08 | `08_modular_m3_rosca_direta_sem_furos` | 4 partes | Não (limpa) | 8× parafuso Allen DIN 912 **M3×18 mm** (rosca direta no material) |
| 09 | `09_modular_m3_porca_sextavada_com_furos` | 4 partes | Sim | 8× parafuso Allen DIN 912 **M3×18 mm** + 8× porca sextavada **M3 DIN 934** |
| 10 | `10_modular_m3_porca_sextavada_sem_furos` | 4 partes | Não (limpa) | 8× parafuso Allen DIN 912 **M3×18 mm** + 8× porca sextavada **M3 DIN 934** |

### Padrão de Furações e Encaixes
- **Furo inferior 1/4"-20 (OBRIGATÓRIO em todas as 10 versões):** rasgo oblongo `10,0 × 6,8 mm` com rebaixo inferior `18,0 × 16,0 × 5,5 mm` (prateleira sólida restante: `4,5 mm`).
- **Furos de acessórios (`com_furos`):** padronizados para **M5** (`Ø4,5 mm` para rosquear direto no PLA/PETG; ajuste `DIAMETRO_FURO_M5` em `scripts/parametros_gaiola.py` para passante `5,3 mm` ou inserto térmico).
- **Furo central do Handle (`com_furos`):** mantido no padrão original — furo central `3/8"-16` (`Ø8,8 mm`) + 2 furos guia anti-giro ARRI (`Ø3,2 × 4,5 mm`, espaçamento `15,0 mm`).
- **Sapata Fria / Cold Shoe (`com_furos`):** padrão ISO 518 com folga FDM (`18,9 mm` interno, `12,6 mm` abertura superior, `2,3 mm` altura do canal), posicionada na aba direita superior e aberta para trás.
- **Alinhamento modular:** espigas retangulares macho/fêmea com folga `0,25 mm` nas 4 juntas para travamento mecânico antes mesmo de apertar os parafusos.

## Coleções / Camadas no Blender

Ao abrir qualquer `.blend` em `modelos_blend/`, use os ícones de visibilidade no Outliner:

- `01_Gaiola_Montada` *(visível por padrão)* — peça única ou 4 partes na posição de uso.
- `02_Mesa_Impressao` *(oculta por padrão)* — cópias já deitadas planas em `Z = 0` para impressão sem suportes.
- `03_Camera_Referencia_A7III` *(visível no viewport, oculta no render)* — envelope 1:1 da Sony A7 III (corpo, grip, baioneta E-mount, EVF/hot shoe e porta da bateria) para conferência de folgas.
- `04_Ferragens_Guia` *(oculta por padrão)* — representação visual dos parafusos Allen, porcas sextavadas e parafuso 1/4"-20.

## Recomendações de Impressão FDM (Ender 3 V3 KE)

- **Material recomendado:** PETG ou ABS/ASA (maior tenacidade e resistência térmica que PLA; PLA+ serve bem para testes).
- **Altura de camada:** `0,20 mm`.
- **Perímetros / Paredes:** `4` a `5` perímetros.
- **Preenchimento:** `35%` a `40%` (giroide).
- **Suportes:** **não necessários** nas versões modulares (cada peça em `stls/<versao>/` já está orientada plana em `Z = 0`; as colunas imprimem deitadas na face externa).
- **Dica de mesa:** as 4 partes somam ~346 mm lado a lado; no fatiador (OrcaSlicer/PrusaSlicer/Creality Print), imprima **2 peças por vez** ou reorganize-as giradas para caber com folga na mesa de `220 × 220 mm`.

## Vistas de Verificação

- `renders/01_iso_com_furos_montada.png` — isométrica com furos M5, handle e sapata fria.
- `renders/02_iso_sem_furos_montada.png` — isométrica limpa (mantendo furo 1/4" inferior).
- `renders/03_frente_com_camera_a7iii.png` — conferência de encaixe com a Sony A7 III.
- `renders/04_lateral_grip_com_furos.png` — perfil ergonômico direito (lado do grip).
- `renders/05_lateral_portas_com_furos.png` — janela de portas HDMI/USB/Mic (lado esquerdo).
- `renders/06_fundo_parafuso_1_4_e_bateria.png` — rasgo/rebaixo 1/4"-20 e abertura da bateria NP-FZ100.
- `renders/07_explodida_4_partes_m4_porca.png` — vista explodida com parafusos e porcas M4 alinhados às ranhuras laterais.
- `renders/08_mesa_impressao_4_partes.png` — orientação plana das 4 partes para impressão sem suportes.

## Como Customizar e Regenerar

Edite qualquer constante (em milímetros) em `scripts/parametros_gaiola.py` e execute:

```bash
/usr/local/bin/blender -b --python /Users/luizcarlospereira/programas/blender/gaiola_v2/scripts/gerar_versoes.py
```

## Nota sobre `referencias/avaliacoes/`

As 6 imagens oficiais do anúncio foram incluídas em `referencias/anuncio/`. As fotos das avaliações dos compradores no AliExpress não puderam ser baixadas automaticamente porque a página carrega avaliações dinamicamente atrás de proteção anti-bot e não havia navegador conectado com depuração remota. Caso queira adicioná-las como referência para futuras revisões, basta salvá-las manualmente em `referencias/avaliacoes/`.
