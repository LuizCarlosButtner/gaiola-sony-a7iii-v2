"""Parâmetros dimensionais e definições das versões da gaiola Sony Alpha A7 III.

Todas as medidas estão em milímetros (1 unidade Blender = 1 mm).
Sistema de coordenadas:
  +X: lado direito da câmera (empunhadura / grip e porta da bateria)
  -X: lado esquerdo da câmera (portas HDMI / USB / microfone)
  +Y: frente da câmera (lente)
  -Y: traseira da câmera (tela LCD e visor EVF)
  +Z: cima (Z = 0 corresponde à face inferior da base)
"""

# Dimensões de referência da Sony Alpha A7 III (ILCE-7M3)
CAMERA_LARGURA = 126.9
CAMERA_ALTURA = 95.6
CAMERA_PROFUNDIDADE_CORPO = 41.0
CAMERA_PROFUNDIDADE_GRIP = 56.0
CAMERA_PROFUNDIDADE_TOTAL = 73.7

# Dimensões principais da gaiola (adaptada para A7 III com folga FDM)
LARGURA_INTERNA = 129.0
ESPESSURA_COLUNA = 11.0
ESPESSURA_BASE = 10.0
ALTURA_INTERNA = 86.0
ESPESSURA_TAMPA = 9.0

X_INTERNO_ESQ = -LARGURA_INTERNA / 2.0  # -64.5
X_INTERNO_DIR = LARGURA_INTERNA / 2.0   # +64.5
X_EXTERNO_ESQ = X_INTERNO_ESQ - ESPESSURA_COLUNA  # -75.5
X_EXTERNO_DIR = X_INTERNO_DIR + ESPESSURA_COLUNA  # +75.5
X_CENTRO_COLUNA_ESQ = (X_EXTERNO_ESQ + X_INTERNO_ESQ) / 2.0  # -70.0
X_CENTRO_COLUNA_DIR = (X_INTERNO_DIR + X_EXTERNO_DIR) / 2.0  # +70.0

Z_BASE_INF = 0.0
Z_BASE_SUP = ESPESSURA_BASE                     # 10.0
Z_TAMPA_INF = Z_BASE_SUP + ALTURA_INTERNA       # 96.0
Z_TAMPA_SUP = Z_TAMPA_INF + ESPESSURA_TAMPA     # 105.0

Y_TRASEIRO = -21.0
Y_FRONTAL_CORPO = 21.0
Y_FRONTAL_GRIP = 39.0
Y_FRONTAL_COLUNA_DIR_BASE = 35.0
Y_FRONTAL_COLUNA_DIR_TOPO = 15.0

# Eixo óptico da lente e centro da rosca 1/4"-20 da câmera
X_EIXO_OPTICO = -10.0
Y_EIXO_TRIPE = 2.0

# Tolerância para encaixes macho/fêmea em impressão FDM
FOLGA_ENCAIXE = 0.25

# Furo inferior obrigatório 1/4"-20 (presente em TODAS as 10 versões)
RASGO_QUARTO_COMPRIMENTO_X = 10.0
RASGO_QUARTO_LARGURA_Y = 6.8
REBAIXO_QUARTO_X = 18.0
REBAIXO_QUARTO_Y = 16.0
REBAIXO_QUARTO_RAIO = 4.0
REBAIXO_QUARTO_PROFUNDIDADE = 5.5  # Prateleira sólida restante = 4.5 mm

# Ressalto traseiro anti-giro na base
RESSALTO_TRASEIRO_X_MIN = -52.0
RESSALTO_TRASEIRO_X_MAX = 52.0
RESSALTO_TRASEIRO_Y_MAX = -18.0
RESSALTO_TRASEIRO_ALTURA = 2.5

# Furações de acessórios (apenas nas versões com_furos)
# 4.5 mm imprime ~4.3 mm em FDM, ideal para rosquear M5 direto no PLA/PETG.
# Para furo passante M5 livre use 5.3 mm; para inserto térmico ajuste ao diâmetro do inserto.
DIAMETRO_FURO_M5 = 4.5

# Furo central superior do handle (mantido no padrão original: 3/8"-16 + pinos ARRI)
X_FURO_HANDLE = -10.0
Y_FURO_HANDLE = 13.5
DIAMETRO_FURO_HANDLE = 8.8
DIAMETRO_PINO_ARRI = 3.2
PROFUNDIDADE_PINO_ARRI = 4.5
ESPACAMENTO_PINOS_ARRI = 15.0

# Sapata fria (Cold Shoe ISO 518) otimizada para impressão FDM
SAPATA_CENTRO_X = 51.0
SAPATA_CENTRO_Y = -3.0
SAPATA_COMPRIMENTO = 20.0
SAPATA_LARGURA_INTERNA = 18.9
SAPATA_ABERTURA_SUPERIOR = 12.6
SAPATA_ALTURA_CANAL = 2.3
SAPATA_ESPESSURA_ABA = 2.1
SAPATA_ESPESSURA_PAREDE = 2.5
SAPATA_ALTURA_BASE = 1.1
SAPATA_BATENTE_FRONTAL = 2.0

# Especificações das ferragens de junção modular (8 parafusos idênticos por versão)
ESPECIFICACOES_JUNTA = {
    "m4_rosca_direta": {
        "nome_amigavel": "M4 rosca direta no material",
        "tipo_parafuso": "M4",
        "modo_fixacao": "rosca_direta",
        "comprimento_parafuso": 20.0,
        "diametro_passante": 4.3,
        "diametro_escareado": 7.6,
        "profundidade_escareado": 4.5,
        "diametro_piloto": 3.5,
        "profundidade_piloto": 15.0,
        "distancia_porca_junta": 0.0,
        "largura_porca": 0.0,
        "altura_porca": 0.0,
        "ferragens_necessarias": "8× parafuso Allen DIN 912 M4×20 mm",
    },
    "m4_porca_sextavada": {
        "nome_amigavel": "M4 com porca sextavada",
        "tipo_parafuso": "M4",
        "modo_fixacao": "porca_sextavada",
        "comprimento_parafuso": 20.0,
        "diametro_passante": 4.3,
        "diametro_escareado": 7.6,
        "profundidade_escareado": 4.5,
        "diametro_piloto": 0.0,
        "profundidade_piloto": 0.0,
        "distancia_porca_junta": 9.0,
        "largura_porca": 7.3,   # Porca M4 DIN 934 (7.0 mm) + folga 0.3 mm (parede lateral: 1.85 mm)
        "altura_porca": 3.6,    # Espessura 3.2 mm + folga 0.4 mm
        "ferragens_necessarias": "8× parafuso Allen DIN 912 M4×20 mm + 8× porca sextavada M4 DIN 934",
    },
    "m3_rosca_direta": {
        "nome_amigavel": "M3 rosca direta no material",
        "tipo_parafuso": "M3",
        "modo_fixacao": "rosca_direta",
        "comprimento_parafuso": 20.0,
        "diametro_passante": 3.3,
        "diametro_escareado": 6.2,
        "profundidade_escareado": 3.5,
        "diametro_piloto": 2.6,
        "profundidade_piloto": 15.0,
        "distancia_porca_junta": 0.0,
        "largura_porca": 0.0,
        "altura_porca": 0.0,
        "ferragens_necessarias": "8× parafuso Allen DIN 912 M3×20 mm",
    },
    "m3_porca_sextavada": {
        "nome_amigavel": "M3 com porca sextavada",
        "tipo_parafuso": "M3",
        "modo_fixacao": "porca_sextavada",
        "comprimento_parafuso": 20.0,
        "diametro_passante": 3.3,
        "diametro_escareado": 6.2,
        "profundidade_escareado": 3.5,
        "diametro_piloto": 0.0,
        "profundidade_piloto": 0.0,
        "distancia_porca_junta": 9.0,
        "largura_porca": 5.7,   # Porca M3 DIN 934 (5.5 mm) + folga 0.2 mm (parede lateral: 2.65 mm)
        "altura_porca": 2.8,    # Espessura 2.4 mm + folga 0.4 mm
        "ferragens_necessarias": "8× parafuso Allen DIN 912 M3×20 mm + 8× porca sextavada M3 DIN 934",
    },
}

# Coordenadas exatas dos 8 parafusos de junção e direção de inserção da porca
PARAFUSOS_COLUNA_ESQ_INF = [
    {"x": X_CENTRO_COLUNA_ESQ, "y": -13.0, "direcao_entrada_y": -1},
    {"x": X_CENTRO_COLUNA_ESQ, "y": 13.0, "direcao_entrada_y": 1},
]
PARAFUSOS_COLUNA_ESQ_SUP = [
    {"x": X_CENTRO_COLUNA_ESQ, "y": -13.0, "direcao_entrada_y": -1},
    {"x": X_CENTRO_COLUNA_ESQ, "y": 13.0, "direcao_entrada_y": 1},
]
PARAFUSOS_COLUNA_DIR_INF = [
    {"x": X_CENTRO_COLUNA_DIR, "y": -13.0, "direcao_entrada_y": -1},
    {"x": X_CENTRO_COLUNA_DIR, "y": 27.0, "direcao_entrada_y": 1},
]
PARAFUSOS_COLUNA_DIR_SUP = [
    {"x": X_CENTRO_COLUNA_DIR, "y": -13.0, "direcao_entrada_y": -1},
    {"x": X_CENTRO_COLUNA_DIR, "y": 7.0, "direcao_entrada_y": 1},
]

# Encaixes macho/fêmea (espigas retangulares) para alinhamento preciso das 4 partes
ENCAIXE_ESQ_INF = {"x": X_CENTRO_COLUNA_ESQ, "y": 0.0, "largura_x": 5.5, "comprimento_y": 12.0, "altura_z": 2.0}
ENCAIXE_ESQ_SUP = {"x": X_CENTRO_COLUNA_ESQ, "y": 0.0, "largura_x": 5.5, "comprimento_y": 12.0, "altura_z": 2.0}
ENCAIXE_DIR_INF = {"x": X_CENTRO_COLUNA_DIR, "y": 7.0, "largura_x": 5.5, "comprimento_y": 14.0, "altura_z": 2.0}
ENCAIXE_DIR_SUP = {"x": X_CENTRO_COLUNA_DIR, "y": -3.0, "largura_x": 5.5, "comprimento_y": 8.0, "altura_z": 2.0}

# Posições dos furos M5 de acessórios (verificadas contra colisões com parafusos e porcas)
FUROS_M5_BASE_VERTICAIS = [
    (-23.0, -13.0),
    (-23.0, 13.0),
    (4.0, -13.0),
    (4.0, 13.0),
]
FUROS_M5_BASE_FRONTAIS = [
    (-22.0, 5.0),
    (2.0, 5.0),
]
FUROS_M5_COLUNA_ESQ_PILAR = [
    (13.5, 30.0),
    (13.5, 41.0),
    (13.5, 52.0),
    (13.5, 63.0),
    (13.5, 74.0),
]
FUROS_M5_COLUNA_ESQ_EXTRA = [
    (-2.0, 18.0),
]
FUROS_M5_COLUNA_DIR_GRADE = [
    (-3.0, 18.0),
    (7.0, 18.0),
    (17.0, 18.0),
    (-3.0, 28.0),
    (7.0, 28.0),
    (17.0, 28.0),
]
FUROS_M5_COLUNA_DIR_MEIO = [
    (-6.0, 44.0),
    (-6.0, 56.0),
    (-6.0, 68.0),
]
FUROS_M5_TAMPA_FRONTAIS = [
    (-32.0, 100.5),
    (-21.0, 100.5),
    (-10.0, 100.5),
    (1.0, 100.5),
    (12.0, 100.5),
]
PROFUNDIDADE_M5_TAMPA_FRONTAL = 6.5  # Mantém >= 1.6 mm de parede até o furo 3/8" do handle
FUROS_M5_TAMPA_VERTICAIS = [
    (-42.0, 11.0),
    (-42.0, 20.0),
    (-30.0, 12.5),
    (10.0, 12.5),
    (22.0, 11.0),
    (22.0, 20.0),
    (-57.0, -10.0),
    (-57.0, 10.0),
]

# Matriz completa das 10 versões a gerar
LISTA_VERSOES = [
    {
        "identificador": "01_inteirica_com_furos",
        "descricao": "Peça única inteiriça com furos M5, handle 3/8\"+ARRI, sapata fria e furo 1/4\" inferior",
        "modo_inteirico": True,
        "com_furos": True,
        "tipo_junta": None,
    },
    {
        "identificador": "02_inteirica_sem_furos",
        "descricao": "Peça única inteiriça limpa (sem furos de acessórios/sapata), mantendo apenas furo 1/4\" inferior",
        "modo_inteirico": True,
        "com_furos": False,
        "tipo_junta": None,
    },
    {
        "identificador": "03_modular_m4_rosca_direta_com_furos",
        "descricao": "4 partes com parafusos M4 rosca direta no material + furos M5, handle e sapata fria",
        "modo_inteirico": False,
        "com_furos": True,
        "tipo_junta": "m4_rosca_direta",
    },
    {
        "identificador": "04_modular_m4_rosca_direta_sem_furos",
        "descricao": "4 partes limpas com parafusos M4 rosca direta no material + furo 1/4\" inferior",
        "modo_inteirico": False,
        "com_furos": False,
        "tipo_junta": "m4_rosca_direta",
    },
    {
        "identificador": "05_modular_m4_porca_sextavada_com_furos",
        "descricao": "4 partes com parafusos M4 + porcas sextavadas laterais + furos M5, handle e sapata fria",
        "modo_inteirico": False,
        "com_furos": True,
        "tipo_junta": "m4_porca_sextavada",
    },
    {
        "identificador": "06_modular_m4_porca_sextavada_sem_furos",
        "descricao": "4 partes limpas com parafusos M4 + porcas sextavadas laterais + furo 1/4\" inferior",
        "modo_inteirico": False,
        "com_furos": False,
        "tipo_junta": "m4_porca_sextavada",
    },
    {
        "identificador": "07_modular_m3_rosca_direta_com_furos",
        "descricao": "4 partes com parafusos M3 rosca direta no material + furos M5, handle e sapata fria",
        "modo_inteirico": False,
        "com_furos": True,
        "tipo_junta": "m3_rosca_direta",
    },
    {
        "identificador": "08_modular_m3_rosca_direta_sem_furos",
        "descricao": "4 partes limpas com parafusos M3 rosca direta no material + furo 1/4\" inferior",
        "modo_inteirico": False,
        "com_furos": False,
        "tipo_junta": "m3_rosca_direta",
    },
    {
        "identificador": "09_modular_m3_porca_sextavada_com_furos",
        "descricao": "4 partes com parafusos M3 + porcas sextavadas laterais + furos M5, handle e sapata fria",
        "modo_inteirico": False,
        "com_furos": True,
        "tipo_junta": "m3_porca_sextavada",
    },
    {
        "identificador": "10_modular_m3_porca_sextavada_sem_furos",
        "descricao": "4 partes limpas com parafusos M3 + porcas sextavadas laterais + furo 1/4\" inferior",
        "modo_inteirico": False,
        "com_furos": False,
        "tipo_junta": "m3_porca_sextavada",
    },
]
