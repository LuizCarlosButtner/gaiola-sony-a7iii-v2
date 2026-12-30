# Índice Organizado de Versões — Gaiola Sony A7 III / A7 IV

Guia rápido para encontrar exatamente qual arquivo imprimir sem confusão.

---

## 1. Kits Prontos para Imprimir (`stls/00_KITS_PRONTOS_PARA_IMPRIMIR/`)

Pasta direta com as 4 peças já selecionadas e numeradas na ordem de montagem:

### A) Gaiola Fina (`6,00 mm`) — Tampa V-Groove **15%** (`0,90 mm`)
Pasta: `stls/00_KITS_PRONTOS_PARA_IMPRIMIR/01_GAIOLA_FINA_6mm_VGROOVE_15pct/`

| Peça | Arquivo | Observação |
|---|---|---|
| Base inferior | `01_base_inferior_fina.stl` | Espessura original (`6,0 mm`) com aba frontal |
| Coluna esquerda (grip) | `02_coluna_esquerda_grip_fina.stl` | Imprime deitada sem suportes |
| Coluna direita (portas) | `03_coluna_direita_portas_fina.stl` | Imprime deitada sem suportes |
| **Tampa superior (escolhida)** | `04_tampa_superior_vgroove_15pct_0_90mm_ESCOLHIDA.stl` | Base reta `Z=0` sem chanfros, sem Cold Shoe, 15 roscas M5, V-groove `15%` (`0,90 mm`) |

### B) Gaiola Grossa Reforçada (`8,20 mm`) — Tampa V-Groove **20%** (`1,64 mm`) + opção **15%** (`1,23 mm`)
Pasta: `stls/00_KITS_PRONTOS_PARA_IMPRIMIR/02_GAIOLA_GROSSA_8_2mm_VGROOVE_20pct/`

| Peça | Arquivo | Observação |
|---|---|---|
| Base inferior | `01_base_inferior_grossa.stl` | Reforçada (`+2,2 mm`) |
| Coluna esquerda (grip) | `02_coluna_esquerda_grip_grossa.stl` | Reforçada (`+2,5 mm` → `8,5 mm`) |
| Coluna direita (portas) | `03_coluna_direita_portas_grossa.stl` | Reforçada (`+2,5 mm` → `8,5 mm`) |
| **Tampa superior (escolhida 20%)** | `04_tampa_superior_vgroove_20pct_1_64mm_ESCOLHIDA.stl` | Base reta `Z=0` sem chanfros, sem Cold Shoe, 15 roscas M5, V-groove `20%` (`1,64 mm`) |
| Tampa alternativa (15%) | `04b_tampa_superior_vgroove_15pct_1_23mm_alternativa.stl` | Mesma tampa grossa com V-groove `15%` (`1,23 mm`) |

---

## 2. Todas as Alturas de V-Groove Preservadas (`vgroove_alturas/`)

Todas as 5 alturas (`10%`, `15%`, `20%`, `30%`, `40%`) continuam salvas nas pastas de cada versão, com base 100% plana sem chanfro, sem Cold Shoe e 15 roscas M5:

### Versão Fina (`6,00 mm` — `stls/01_original_mesma_espessura_4_partes/vgroove_alturas/`)
- `tampa_vgroove_fina_10pct_0_60mm.stl` (`10%` — dobradiça `0,60 mm`)
- `tampa_vgroove_fina_15pct_0_90mm_ESCOLHIDA.stl` (`15%` — dobradiça `0,90 mm` **[ESCOLHIDA]**)
- `tampa_vgroove_fina_20pct_1_20mm.stl` (`20%` — dobradiça `1,20 mm`)
- `tampa_vgroove_fina_30pct_1_80mm.stl` (`30%` — dobradiça `1,80 mm`)
- `tampa_vgroove_fina_40pct_2_40mm.stl` (`40%` — dobradiça `2,40 mm`)

### Versão Grossa (`8,20 mm` — `stls/02_reforcada_mais_grossa_4_partes/vgroove_alturas/`)
- `tampa_vgroove_grossa_10pct_0_82mm.stl` (`10%` — dobradiça `0,82 mm`)
- `tampa_vgroove_grossa_15pct_1_23mm.stl` (`15%` — dobradiça `1,23 mm` **[NOVA 15%]**)
- `tampa_vgroove_grossa_20pct_1_64mm_ESCOLHIDA.stl` (`20%` — dobradiça `1,64 mm` **[ESCOLHIDA]**)
- `tampa_vgroove_grossa_30pct_2_46mm.stl` (`30%` — dobradiça `2,46 mm`)
- `tampa_vgroove_grossa_40pct_3_28mm.stl` (`40%` — dobradiça `3,28 mm`)

---

## 3. Demais Versões e Peças Preservadas (`stls/`)

| Pasta | Conteúdo |
|---|---|
| `01_original_mesma_espessura_4_partes/` | Base, colunas, `tampa_superior.stl` (curva original), `tampa_superior_plana_vgroove.stl` (15%) e `conjunto_montado.stl` |
| `02_reforcada_mais_grossa_4_partes/` | Base, colunas, `tampa_superior.stl` (curva reforçada), `tampa_superior_plana_vgroove.stl` (20%) e `conjunto_montado.stl` |
| `03_reforcada_topo_avancado_frente_4_partes/` | Versão reforçada com topo avançado para frente dos botões |
| `04_reforcada_colunas_altas_topo_reto_rosca_m4/` | Colunas altas, topo reto, base 90° sem chanfro, rosca direta M4 |
| `05_reforcada_colunas_altas_topo_reto_porca_m4/` | Colunas altas, topo reto, base 90° sem chanfro, alojamento para porca sextavada M4 |
| `teste_rosca_m4_5_furos/` | Bloco de calibração M4 com 5 furos (`3,8` / `3,6` / `3,5` / `3,4` / `3,2 mm`) |
