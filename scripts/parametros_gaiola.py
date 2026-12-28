"""Parâmetros dimensionais refinados (v2 esguia) para Sony Alpha A7 III e A7 IV.

Todas as medidas estão em milímetros (1 unidade Blender = 1 mm).
Compatibilidade:
  - Sony Alpha A7 III (126,9 × 95,6 × 73,7 mm)
  - Sony Alpha A7 IV  (131,3 × 96,4 × 79,8 mm)
Largura externa nominal: 146,1 mm (colunas esguias de 6,8 mm, base 7,5 mm, tampa 7,0 mm).

Sistema de coordenadas:
  +X: lado direito da câmera (empunhadura / grip e porta da bateria)
  -X: lado esquerdo da câmera (portas HDMI / USB / microfone)
  +Y: frente da câmera (lente)
  -Y: traseira da câmera (tela LCD e visor EVF)
  +Z: cima (Z = 0 corresponde à face inferior da base)
"""

# Dimensões de referência da Sony Alpha A7 IV (envelope maior entre A7 III e A7 IV)
CAMERA_LARGURA = 131.3
CAMERA_ALTURA = 96.4
CAMERA_PROFUNDIDADE_CORPO = 42.0
CAMERA_PROFUNDIDADE_GRIP = 58.0

# Dimensões principais esguias da gaiola
LARGURA_INTERNA = 132.5
ESPESSURA_COLUNA = 6.8
ESPESSURA_BASE = 7.5
ALTURA_INTERNA = 85.0
ESPESSURA_TAMPA = 7.0

X_INTERNO_ESQ = -LARGURA_INTERNA / 2.0  # -66.25
X_INTERNO_DIR = LARGURA_INTERNA / 2.0   # +66.25
X_EXTERNO_ESQ = X_INTERNO_ESQ - ESPESSURA_COLUNA  # -73.05
X_EXTERNO_DIR = X_INTERNO_DIR + ESPESSURA_COLUNA  # +73.05
X_CENTRO_COLUNA_ESQ = (X_EXTERNO_ESQ + X_INTERNO_ESQ) / 2.0  # -69.65
X_CENTRO_COLUNA_DIR = (X_INTERNO_DIR + X_EXTERNO_DIR) / 2.0  # +69.65

Z_BASE_INF = 0.0
Z_BASE_SUP = ESPESSURA_BASE                     # 7.5
Z_TAMPA_INF = Z_BASE_SUP + ALTURA_INTERNA       # 92.5
Z_TAMPA_SUP = Z_TAMPA_INF + ESPESSURA_TAMPA     # 99.5

Y_TRASEIRO = -19.0
Y_FRONTAL_CORPO = 19.0
Y_FRONTAL_GRIP = 36.0
Y_FRONTAL_COLUNA_DIR_BASE = 32.0
Y_FRONTAL_COLUNA_DIR_TOPO = 12.0

# Eixo óptico da lente e centro da rosca 1/4"-20 da câmera
X_EIXO_OPTICO = -10.0
Y_EIXO_TRIPE = 1.5

# Tolerância para encaixes macho/fêmea em impressão FDM
FOLGA_ENCAIXE = 0.25

# Furo inferior obrigatório 1/4"-20 (presente em TODAS as 10 versões)
RASGO_QUARTO_COMPRIMENTO_X = 9.5
RASGO_QUARTO_LARGURA_Y = 6.8
REBAIXO_QUARTO_X = 17.0
REBAIXO_QUARTO_Y = 15.0
REBAIXO_QUARTO_RAIO = 3.5
REBAIXO_QUARTO_PROFUNDIDADE = 4.0  # Prateleira sólida restante = 3.5 mm

# Aba frontal anti-giro ("mini sacada" abaixo da lente para travar a câmera)
ABA_FRONTAL_X_MIN = -38.0
ABA_FRONTAL_X_MAX = 14.0
ABA_FRONTAL_Y_MIN = 15.2
ABA_FRONTAL_Y_MAX = 19.0
ABA_FRONTAL_ALTURA_LATERAL = 7.5   # Sobe até Z = 15.0 mm nas pontas
ABA_FRONTAL_ALTURA_CENTRO = 3.5    # Recorte suave abaixo da baioneta (Z = 11.0 mm)

# Ressalto traseiro anti-giro na base
RESSALTO_TRASEIRO_X_MIN = -52.0
RESSALTO_TRASEIRO_X_MAX = 52.0
RESSALTO_TRASEIRO_Y_MAX = -16.5
RESSALTO_TRASEIRO_ALTURA = 2.0

# Furações de acessórios (apenas nas versões com_furos)
# 4.5 mm imprime ~4.3 mm em FDM, ideal para rosquear M5 direto no PLA/PETG.
DIAMETRO_FURO_M5 = 4.5

# Furo central superior do handle (mantido no padrão original: 3/8"-16 + pinos ARRI)
X_FURO_HANDLE = -10.0
Y_FURO_HANDLE = 13.5
DIAMETRO_FURO_HANDLE = 8.8
DIAMETRO_PINO_ARRI = 3.2
PROFUNDIDADE_PINO_ARRI = 3.5
ESPACAMENTO_PINOS_ARRI = 15.0

# Sapata fria (Cold Shoe ISO 518) integrada e mais baixa na aba direita
SAPATA_CENTRO_X = 50.0
SAPATA_CENTRO_Y = -3.0
SAPATA_COMPRIMENTO = 18.0
SAPATA_LARGURA_INTERNA = 18.9
SAPATA_ABERTURA_SUPERIOR = 12.6
SAPATA_ALTURA_CANAL = 2.2
SAPATA_ESPESSURA_ABA = 1.9
SAPATA_ESPESSURA_PAREDE = 2.2
SAPATA_ALTURA_BASE = 0.4
SAPATA_BATENTE_FRONTAL = 1.8

# Especificações das ferragens de junção modular (8 parafusos idênticos por versão)
# Nas versões com porca sextavada, a coluna recebe um flange externo discreto apenas na zona
# da junta (13 mm) para garantir parede sólida ao redor da porca sem invadir o vão interno.
ESPECIFICACOES_JUNTA = {
    "m4_rosca_direta": {
        "nome_amigavel": "M4 rosca direta no material",
        "tipo_parafuso": "M4",
        "modo_fixacao": "rosca_direta",
        "comprimento_parafuso": 20.0,
        "diametro_passante": 4.3,
        "diametro_escareado": 7.6,
        "profundidade_escareado": 3.8,
        "diametro_piloto": 3.5,
        "profundidade_piloto": 14.0,
        "distancia_porca_junta": 0.0,
        "largura_porca": 0.0,
        "altura_porca": 0.0,
        "flange_externo_x": 0.0,
        "ferragens_necessarias": "8× parafuso Allen DIN 912 M4×20 mm",
    },
    "m4_porca_sextavada": {
        "nome_amigavel": "M4 com porca sextavada",
        "tipo_parafuso": "M4",
        "modo_fixacao": "porca_sextavada",
        "comprimento_parafuso": 20.0,
        "diametro_passante": 4.3,
        "diametro_escareado": 7.6,
        "profundidade_escareado": 3.8,
        "diametro_piloto": 0.0,
        "profundidade_piloto": 0.0,
        "distancia_porca_junta": 7.5,
        "largura_porca": 7.3,
        "altura_porca": 3.6,
        "flange_externo_x": 3.2,  # Espessura local na junta = 10.0 mm (parede sólida 1.35 mm/lado)
        "ferragens_necessarias": "8× parafuso Allen DIN 912 M4×20 mm + 8× porca sextavada M4 DIN 934",
    },
    "m3_rosca_direta": {
        "nome_amigavel": "M3 rosca direta no material",
        "tipo_parafuso": "M3",
        "modo_fixacao": "rosca_direta",
        "comprimento_parafuso": 18.0,
        "diametro_passante": 3.3,
        "diametro_escareado": 6.2,
        "profundidade_escareado": 3.2,
        "diametro_piloto": 2.6,
        "profundidade_piloto": 13.0,
        "distancia_porca_junta": 0.0,
        "largura_porca": 0.0,
        "altura_porca": 0.0,
        "flange_externo_x": 0.0,
        "ferragens_necessarias": "8× parafuso Allen DIN 912 M3×18 mm",
    },
    "m3_porca_sextavada": {
        "nome_amigavel": "M3 com porca sextavada",
        "tipo_parafuso": "M3",
        "modo_fixacao": "porca_sextavada",
        "comprimento_parafuso": 18.0,
        "diametro_passante": 3.3,
        "diametro_escareado": 6.2,
        "profundidade_escareado": 3.2,
        "diametro_piloto": 0.0,
        "profundidade_piloto": 0.0,
        "distancia_porca_junta": 7.5,
        "largura_porca": 5.7,
        "altura_porca": 2.8,
        "flange_externo_x": 2.0,  # Espessura local na junta = 8.8 mm (parede sólida 1.55 mm/lado)
        "ferragens_necessarias": "8× parafuso Allen DIN 912 M3×18 mm + 8× porca sextavada M3 DIN 934",
    },
}

# Coordenadas exatas dos 8 parafusos de junção e direção de inserção da porca
PARAFUSOS_COLUNA_ESQ_INF = [
    {"x": X_CENTRO_COLUNA_ESQ, "y": -12.0, "direcao_entrada_y": -1},
    {"x": X_CENTRO_COLUNA_ESQ, "y": 12.0, "direcao_entrada_y": 1},
]
PARAFUSOS_COLUNA_ESQ_SUP = [
    {"x": X_CENTRO_COLUNA_ESQ, "y": -12.0, "direcao_entrada_y": -1},
    {"x": X_CENTRO_COLUNA_ESQ, "y": 12.0, "direcao_entrada_y": 1},
]
PARAFUSOS_COLUNA_DIR_INF = [
    {"x": X_CENTRO_COLUNA_DIR, "y": -12.0, "direcao_entrada_y": -1},
    {"x": X_CENTRO_COLUNA_DIR, "y": 24.5, "direcao_entrada_y": 1},
]
PARAFUSOS_COLUNA_DIR_SUP = [
    {"x": X_CENTRO_COLUNA_DIR, "y": -12.0, "direcao_entrada_y": -1},
    {"x": X_CENTRO_COLUNA_DIR, "y": 5.5, "direcao_entrada_y": 1},
]

# Encaixes macho/fêmea (espigas retangulares) proporcionais à coluna de 6.8 mm
ENCAIXE_ESQ_INF = {"x": X_CENTRO_COLUNA_ESQ, "y": 0.0, "largura_x": 3.4, "comprimento_y": 10.0, "altura_z": 1.8}
ENCAIXE_ESQ_SUP = {"x": X_CENTRO_COLUNA_ESQ, "y": 0.0, "largura_x": 3.4, "comprimento_y": 10.0, "altura_z": 1.8}
ENCAIXE_DIR_INF = {"x": X_CENTRO_COLUNA_DIR, "y": 6.25, "largura_x": 3.4, "comprimento_y": 12.0, "altura_z": 1.8}
ENCAIXE_DIR_SUP = {"x": X_CENTRO_COLUNA_DIR, "y": -3.25, "largura_x": 3.4, "comprimento_y": 7.0, "altura_z": 1.8}

# Posições dos furos M5 de acessórios (distribuídos nas superfícies mais finas)
FUROS_M5_BASE_VERTICAIS = [
    (-22.0, -11.5),
    (-22.0, 10.5),
    (2.0, -11.5),
    (2.0, 10.5),
]
FUROS_M5_BASE_FRONTAIS = [
    (-28.0, 8.5),
    (6.0, 8.5),
]
FUROS_M5_COLUNA_ESQ_PILAR = [
    (12.5, 28.0),
    (12.5, 39.0),
    (12.5, 50.0),
    (12.5, 61.0),
    (12.5, 72.0),
]
FUROS_M5_COLUNA_ESQ_EXTRA = [
    (-1.0, 16.0),
]
FUROS_M5_COLUNA_DIR_GRADE = [
    (-2.0, 16.5),
    (7.5, 16.5),
    (17.0, 16.5),
    (-2.0, 26.5),
    (7.5, 26.5),
    (17.0, 26.5),
]
FUROS_M5_COLUNA_DIR_MEIO = [
    (-6.0, 42.0),
    (-6.0, 54.0),
    (-6.0, 66.0),
]
FUROS_M5_TAMPA_FRONTAIS = [
    (-32.0, 96.0),
    (-21.0, 96.0),
    (-10.0, 96.0),
    (1.0, 96.0),
    (12.0, 96.0),
]
PROFUNDIDADE_M5_TAMPA_FRONTAL = 6.0  # Mantém >= 1.5 mm de parede até o furo 3/8" do handle
FUROS_M5_TAMPA_VERTICAIS = [
    (-42.0, 10.5),
    (-42.0, 19.0),
    (-30.0, 12.5),
    (10.0, 12.5),
    (22.0, 10.5),
    (22.0, 19.0),
    (-57.0, -9.0),
    (-57.0, 9.0),
]

# Matriz completa das 10 versões a gerar
LISTA_VERSOES = [
    {
        "identificador": "01_inteirica_com_furos",
        "descricao": "Peça única inteiriça esguia com furos M5, handle 3/8\"+ARRI, sapata fria e furo 1/4\" inferior",
        "modo_inteirico": True,
        "com_furos": True,
        "tipo_junta": None,
    },
    {
        "identificador": "02_inteirica_sem_furos",
        "descricao": "Peça única inteiriça esguia limpa (sem furos de acessórios/sapata), mantendo furo 1/4\" inferior",
        "modo_inteirico": True,
        "com_furos": False,
        "tipo_junta": None,
    },
    {
        "identificador": "03_modular_m4_rosca_direta_com_furos",
        "descricao": "4 partes esguias com parafusos M4 rosca direta + furos M5, handle e sapata fria",
        "modo_inteirico": False,
        "com_furos": True,
        "tipo_junta": "m4_rosca_direta",
    },
    {
        "identificador": "04_modular_m4_rosca_direta_sem_furos",
        "descricao": "4 partes esguias limpas com parafusos M4 rosca direta + furo 1/4\" inferior",
        "modo_inteirico": False,
        "com_furos": False,
        "tipo_junta": "m4_rosca_direta",
    },
    {
        "identificador": "05_modular_m4_porca_sextavada_com_furos",
        "descricao": "4 partes esguias com parafusos M4 + porcas sextavadas em flange local + furos M5, handle e sapata",
        "modo_inteirico": False,
        "com_furos": True,
        "tipo_junta": "m4_porca_sextavada",
    },
    {
        "identificador": "06_modular_m4_porca_sextavada_sem_furos",
        "descricao": "4 partes esguias limpas com parafusos M4 + porcas sextavadas em flange local + furo 1/4\"",
        "modo_inteirico": False,
        "com_furos": False,
        "tipo_junta": "m4_porca_sextavada",
    },
    {
        "identificador": "07_modular_m3_rosca_direta_com_furos",
        "descricao": "4 partes esguias com parafusos M3 rosca direta + furos M5, handle e sapata fria",
        "modo_inteirico": False,
        "com_furos": True,
        "tipo_junta": "m3_rosca_direta",
    },
    {
        "identificador": "08_modular_m3_rosca_direta_sem_furos",
        "descricao": "4 partes esguias limpas com parafusos M3 rosca direta + furo 1/4\" inferior",
        "modo_inteirico": False,
        "com_furos": False,
        "tipo_junta": "m3_rosca_direta",
    },
    {
        "identificador": "09_modular_m3_porca_sextavada_com_furos",
        "descricao": "4 partes esguias com parafusos M3 + porcas sextavadas em flange local + furos M5, handle e sapata",
        "modo_inteirico": False,
        "com_furos": True,
        "tipo_junta": "m3_porca_sextavada",
    },
    {
        "identificador": "10_modular_m3_porca_sextavada_sem_furos",
        "descricao": "4 partes esguias limpas com parafusos M3 + porcas sextavadas em flange local + furo 1/4\"",
        "modo_inteirico": False,
        "com_furos": False,
        "tipo_junta": "m3_porca_sextavada",
    },
]
