"""Construtores geométricos paramétricos em bmesh para a gaiola Sony Alpha A7 III.

Todas as funções, variáveis e comentários seguem estritamente o idioma Português (PT-BR).
Utiliza o solver booleano MANIFOLD do Blender 4.5 LTS com fallback automático para EXACT
caso alguma malha apresente arestas não-manifold.
"""

import math
import bmesh
import bpy
from mathutils import Matrix, Vector

import parametros_gaiola as par


def _garantir_sentido_anti_horario(pontos_2d):
    """Garante que a lista de vértices 2D esteja orientada no sentido anti-horário."""
    area_dobrada = 0.0
    total = len(pontos_2d)
    for i in range(total):
        x1, y1 = pontos_2d[i]
        x2, y2 = pontos_2d[(i + 1) % total]
        area_dobrada += (x1 * y2) - (x2 * y1)
    if area_dobrada < 0.0:
        return list(reversed(pontos_2d))
    return list(pontos_2d)


def arredondar_poligono_2d(pontos_2d, raios_cantos, segmentos_arco=8):
    """Gera contorno 2D com cantos arredondados a partir de vértices e raios por canto."""
    if isinstance(raios_cantos, (int, float)):
        raios = [float(raios_cantos)] * len(pontos_2d)
    else:
        raios = [float(r) for r in raios_cantos]

    contorno = []
    total = len(pontos_2d)
    for i in range(total):
        p_ant = Vector(pontos_2d[(i - 1) % total])
        p_atual = Vector(pontos_2d[i])
        p_prox = Vector(pontos_2d[(i + 1) % total])

        v1 = p_ant - p_atual
        v2 = p_prox - p_atual
        comp1 = v1.length
        comp2 = v2.length
        raio = raios[i]

        if raio <= 1e-4 or comp1 <= 1e-4 or comp2 <= 1e-4:
            contorno.append((p_atual.x, p_atual.y))
            continue

        u1 = v1.normalized()
        u2 = v2.normalized()
        produto_escalar = max(-0.9999, min(0.9999, u1.dot(u2)))
        angulo = math.acos(produto_escalar)
        if abs(angulo - math.pi) < 1e-3 or angulo < 1e-3:
            contorno.append((p_atual.x, p_atual.y))
            continue

        tangente = math.tan(angulo / 2.0)
        dist_tangente = raio / tangente
        limite = 0.45 * min(comp1, comp2)
        if dist_tangente > limite:
            dist_tangente = limite
            raio = dist_tangente * tangente

        t1 = p_atual + u1 * dist_tangente
        t2 = p_atual + u2 * dist_tangente
        bissetriz = (u1 + u2).normalized()
        dist_centro = raio / math.sin(angulo / 2.0)
        centro = p_atual + bissetriz * dist_centro

        ang1 = math.atan2(t1.y - centro.y, t1.x - centro.x)
        ang2 = math.atan2(t2.y - centro.y, t2.x - centro.x)
        delta = ang2 - ang1
        while delta <= -math.pi:
            delta += 2.0 * math.pi
        while delta > math.pi:
            delta -= 2.0 * math.pi

        for s in range(segmentos_arco + 1):
            frac = s / float(segmentos_arco)
            ang = ang1 + delta * frac
            contorno.append((centro.x + raio * math.cos(ang), centro.y + raio * math.sin(ang)))

    # Remove pontos duplicados muito próximos para evitar faces degeneradas
    limpo = []
    for pt in contorno:
        if not limpo or math.hypot(pt[0] - limpo[-1][0], pt[1] - limpo[-1][1]) > 1e-3:
            limpo.append(pt)
    if len(limpo) > 2 and math.hypot(limpo[0][0] - limpo[-1][0], limpo[0][1] - limpo[-1][1]) <= 1e-3:
        limpo.pop()
    return _garantir_sentido_anti_horario(limpo)


def _vincular_objeto(nome, malha_bm, colecao=None):
    """Converte um BMesh em objeto Blender e vincula à coleção informada."""
    bmesh.ops.recalc_face_normals(malha_bm, faces=malha_bm.faces)
    malha = bpy.data.meshes.new(nome)
    malha_bm.to_mesh(malha)
    malha_bm.free()
    malha.update()
    objeto = bpy.data.objects.new(nome, malha)
    if colecao is None:
        bpy.context.scene.collection.objects.link(objeto)
    else:
        colecao.objects.link(objeto)
    return objeto


def criar_prisma_poligono_arredondado(nome, pontos_2d, raios_cantos, z_min, z_max, segmentos_arco=8, colecao=None):
    """Cria prisma extrudado ao longo do eixo Z a partir de polígono 2D em XY."""
    contorno = arredondar_poligono_2d(pontos_2d, raios_cantos, segmentos_arco=segmentos_arco)
    malha_bm = bmesh.new()
    verts_inf = [malha_bm.verts.new((x, y, z_min)) for x, y in contorno]
    verts_sup = [malha_bm.verts.new((x, y, z_max)) for x, y in contorno]
    malha_bm.faces.new(list(reversed(verts_inf)))
    malha_bm.faces.new(verts_sup)
    total = len(contorno)
    for i in range(total):
        j = (i + 1) % total
        malha_bm.faces.new([verts_inf[i], verts_inf[j], verts_sup[j], verts_sup[i]])
    return _vincular_objeto(nome, malha_bm, colecao=colecao)


def criar_prisma_perfil_yz(nome, pontos_yz, raios_cantos, x_min, x_max, segmentos_arco=8, colecao=None):
    """Cria prisma extrudado ao longo do eixo X a partir de perfil 2D no plano YZ."""
    contorno = arredondar_poligono_2d(pontos_yz, raios_cantos, segmentos_arco=segmentos_arco)
    malha_bm = bmesh.new()
    verts_esq = [malha_bm.verts.new((x_min, y, z)) for y, z in contorno]
    verts_dir = [malha_bm.verts.new((x_max, y, z)) for y, z in contorno]
    malha_bm.faces.new(list(reversed(verts_esq)))
    malha_bm.faces.new(verts_dir)
    total = len(contorno)
    for i in range(total):
        j = (i + 1) % total
        malha_bm.faces.new([verts_esq[i], verts_esq[j], verts_dir[j], verts_dir[i]])
    return _vincular_objeto(nome, malha_bm, colecao=colecao)


def criar_prisma_perfil_xz(nome, pontos_xz, raios_cantos, y_min, y_max, segmentos_arco=6, colecao=None):
    """Cria prisma extrudado ao longo do eixo Y a partir de perfil 2D no plano XZ."""
    contorno = arredondar_poligono_2d(pontos_xz, raios_cantos, segmentos_arco=segmentos_arco)
    malha_bm = bmesh.new()
    verts_tras = [malha_bm.verts.new((x, y_min, z)) for x, z in contorno]
    verts_frente = [malha_bm.verts.new((x, y_max, z)) for x, z in contorno]
    malha_bm.faces.new(verts_tras)
    malha_bm.faces.new(list(reversed(verts_frente)))
    total = len(contorno)
    for i in range(total):
        j = (i + 1) % total
        malha_bm.faces.new([verts_tras[i], verts_frente[i], verts_frente[j], verts_tras[j]])
    return _vincular_objeto(nome, malha_bm, colecao=colecao)


def criar_retangulo_arredondado_xy(nome, x_min, x_max, y_min, y_max, raio, z_min, z_max, segmentos_arco=8, colecao=None):
    """Atalho para criar prisma retangular arredondado no plano XY."""
    pontos = [(x_min, y_min), (x_max, y_min), (x_max, y_max), (x_min, y_max)]
    return criar_prisma_poligono_arredondado(nome, pontos, raio, z_min, z_max, segmentos_arco=segmentos_arco, colecao=colecao)


def criar_caixa(nome, x_min, x_max, y_min, y_max, z_min, z_max, colecao=None):
    """Cria paralelepípedo reto fechado."""
    pontos = [(x_min, y_min), (x_max, y_min), (x_max, y_max), (x_min, y_max)]
    return criar_prisma_poligono_arredondado(nome, pontos, 0.0, z_min, z_max, segmentos_arco=1, colecao=colecao)


def criar_cilindro_corte(nome, centro, diametro, comprimento, eixo="Z", segmentos=32, colecao=None):
    """Cria cilindro orientado nos eixos X, Y ou Z centrado em `centro`."""
    malha_bm = bmesh.new()
    bmesh.ops.create_cone(
        malha_bm,
        cap_ends=True,
        cap_tris=False,
        segments=segmentos,
        radius1=diametro / 2.0,
        radius2=diametro / 2.0,
        depth=comprimento,
    )
    if eixo == "X":
        bmesh.ops.rotate(malha_bm, verts=malha_bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2.0, 3, "Y"))
    elif eixo == "Y":
        bmesh.ops.rotate(malha_bm, verts=malha_bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2.0, 3, "X"))
    bmesh.ops.translate(malha_bm, verts=malha_bm.verts, vec=Vector(centro))
    return _vincular_objeto(nome, malha_bm, colecao=colecao)


def criar_rasgo_oblongo_z(nome, centro_x, centro_y, comprimento_x, largura_y, z_min, z_max, segmentos=12):
    """Cria prisma oblongo (estádio) ao longo do eixo X extrudado em Z."""
    raio = largura_y / 2.0
    meio_reto = max(0.0, (comprimento_x - largura_y) / 2.0)
    contorno = []
    for s in range(segmentos + 1):
        ang = -math.pi / 2.0 + math.pi * (s / float(segmentos))
        contorno.append((centro_x + meio_reto + raio * math.cos(ang), centro_y + raio * math.sin(ang)))
    for s in range(segmentos + 1):
        ang = math.pi / 2.0 + math.pi * (s / float(segmentos))
        contorno.append((centro_x - meio_reto + raio * math.cos(ang), centro_y + raio * math.sin(ang)))
    malha_bm = bmesh.new()
    verts_inf = [malha_bm.verts.new((x, y, z_min)) for x, y in contorno]
    verts_sup = [malha_bm.verts.new((x, y, z_max)) for x, y in contorno]
    malha_bm.faces.new(list(reversed(verts_inf)))
    malha_bm.faces.new(verts_sup)
    total = len(contorno)
    for i in range(total):
        j = (i + 1) % total
        malha_bm.faces.new([verts_inf[i], verts_inf[j], verts_sup[j], verts_sup[i]])
    return _vincular_objeto(nome, malha_bm)


def criar_bolso_porca_sextavada(nome, x, y, z_centro, largura_entre_faces, altura, direcao_entrada_y, y_saida_externa):
    """Cria alojamento lateral para porca sextavada com ranhura de inserção saindo em Y.

    As faces planas paralelas ao eixo X travam a porca contra rotação.
    O fundo hexagonal em V encosta a porca exatamente sobre o eixo do parafuso.
    """
    meia_largura = largura_entre_faces / 2.0
    raio_vertice = largura_entre_faces / math.sqrt(3.0)
    z_min = z_centro - altura / 2.0
    z_max = z_centro + altura / 2.0

    if direcao_entrada_y > 0:
        pontos = [
            (x - meia_largura, y_saida_externa),
            (x - meia_largura, y - raio_vertice / 2.0),
            (x, y - raio_vertice),
            (x + meia_largura, y - raio_vertice / 2.0),
            (x + meia_largura, y_saida_externa),
        ]
    else:
        pontos = [
            (x - meia_largura, y + raio_vertice / 2.0),
            (x - meia_largura, y_saida_externa),
            (x + meia_largura, y_saida_externa),
            (x + meia_largura, y + raio_vertice / 2.0),
            (x, y + raio_vertice),
        ]
    return criar_prisma_poligono_arredondado(nome, pontos, 0.0, z_min, z_max, segmentos_arco=1)


def remover_objeto_e_malha(objeto):
    """Remove definitivamente um objeto e libera sua malha órfã da memória."""
    malha = objeto.data if objeto.type == "MESH" else None
    bpy.data.objects.remove(objeto, do_unlink=True)
    if malha is not None and malha.users == 0:
        bpy.data.meshes.remove(malha)


def validar_malha_estanque(objeto):
    """Verifica integridade da malha para impressão 3D (estanqueidade, volume e dimensões)."""
    malha_bm = bmesh.new()
    malha_bm.from_mesh(objeto.data)
    malha_bm.edges.ensure_lookup_table()
    malha_bm.verts.ensure_lookup_table()
    malha_bm.faces.ensure_lookup_table()

    arestas_nao_manifold = sum(1 for a in malha_bm.edges if not a.is_manifold)
    arestas_abertas = sum(1 for a in malha_bm.edges if a.is_boundary)
    vertices_soltos = sum(1 for v in malha_bm.verts if len(v.link_edges) == 0)
    volume_mm3 = abs(malha_bm.calc_volume())
    total_triangulos = sum(max(1, len(f.verts) - 2) for f in malha_bm.faces)
    malha_bm.free()

    coords = [objeto.matrix_world @ Vector(c) for c in objeto.bound_box]
    dim_x = max(v.x for v in coords) - min(v.x for v in coords)
    dim_y = max(v.y for v in coords) - min(v.y for v in coords)
    dim_z = max(v.z for v in coords) - min(v.z for v in coords)

    return {
        "nome": objeto.name,
        "estanque": (arestas_nao_manifold == 0 and arestas_abertas == 0 and vertices_soltos == 0),
        "arestas_nao_manifold": arestas_nao_manifold,
        "arestas_abertas": arestas_abertas,
        "vertices_soltos": vertices_soltos,
        "triangulos": total_triangulos,
        "volume_cm3": round(volume_mm3 / 1000.0, 2),
        "dimensoes_mm": [round(dim_x, 2), round(dim_y, 2), round(dim_z, 2)],
    }


def _contar_nao_manifold(objeto):
    """Conta rapidamente arestas não-manifold e abertas sem montar relatório completo."""
    malha_bm = bmesh.new()
    malha_bm.from_mesh(objeto.data)
    ruins = sum(1 for a in malha_bm.edges if (not a.is_manifold) or a.is_boundary)
    malha_bm.free()
    return ruins


def aplicar_booleano(objeto_alvo, objeto_ferramenta, operacao="DIFFERENCE"):
    """Aplica operação booleana usando MANIFOLD (fallback EXACT) e remove a ferramenta."""
    malha_backup = objeto_alvo.data.copy()
    bpy.context.view_layer.update()

    modificador = objeto_alvo.modifiers.new(name="Booleano_Temp", type="BOOLEAN")
    modificador.operation = operacao
    modificador.solver = "MANIFOLD"
    modificador.object = objeto_ferramenta

    bpy.ops.object.select_all(action="DESELECT")
    objeto_alvo.select_set(True)
    bpy.context.view_layer.objects.active = objeto_alvo
    bpy.ops.object.modifier_apply(modifier=modificador.name)

    if _contar_nao_manifold(objeto_alvo) > 0:
        # Tenta novamente com solver EXACT preservando o backup original
        malha_ruim = objeto_alvo.data
        objeto_alvo.data = malha_backup
        if malha_ruim.users == 0:
            bpy.data.meshes.remove(malha_ruim)
        modificador = objeto_alvo.modifiers.new(name="Booleano_Exact", type="BOOLEAN")
        modificador.operation = operacao
        modificador.solver = "EXACT"
        modificador.object = objeto_ferramenta
        bpy.ops.object.modifier_apply(modifier=modificador.name)
    else:
        if malha_backup.users == 0:
            bpy.data.meshes.remove(malha_backup)

    remover_objeto_e_malha(objeto_ferramenta)


def unir_objetos(objeto_alvo, lista_ferramentas):
    """Une sequencialmente uma lista de objetos sólidos ao objeto alvo."""
    for ferramenta in lista_ferramentas:
        aplicar_booleano(objeto_alvo, ferramenta, operacao="UNION")


def recortar_objetos(objeto_alvo, lista_ferramentas):
    """Subtrai sequencialmente uma lista de ferramentas sólidas do objeto alvo."""
    for ferramenta in lista_ferramentas:
        aplicar_booleano(objeto_alvo, ferramenta, operacao="DIFFERENCE")


def criar_espiga_alinhamento(nome, espec_encaixe, z_base, apontar_cima=True, chanfrada=False):
    """Cria espiga retangular (encaixe macho) para alinhamento entre partes modulares."""
    cx = espec_encaixe["x"]
    cy = espec_encaixe["y"]
    lx = espec_encaixe["largura_x"] / 2.0
    ly = espec_encaixe["comprimento_y"] / 2.0
    alt = espec_encaixe["altura_z"]
    penetracao = 0.5

    if apontar_cima:
        z_in = z_base - penetracao
        z_out = z_base + alt
    else:
        z_in = z_base + penetracao
        z_out = z_base - alt

    if not chanfrada:
        return criar_retangulo_arredondado_xy(
            nome, cx - lx, cx + lx, cy - ly, cy + ly, 0.8, min(z_in, z_out), max(z_in, z_out), segmentos_arco=4
        )

    # Espiga com chanfro suave na ponta e na base X para facilitar encaixe e impressão
    z0, z1 = min(z_in, z_out), max(z_in, z_out)
    malha_bm = bmesh.new()
    reducao = 0.35
    verts_base = [
        malha_bm.verts.new((cx - lx, cy - ly, z0)),
        malha_bm.verts.new((cx + lx, cy - ly, z0)),
        malha_bm.verts.new((cx + lx, cy + ly, z0)),
        malha_bm.verts.new((cx - lx, cy + ly, z0)),
    ]
    verts_topo = [
        malha_bm.verts.new((cx - (lx - reducao), cy - (ly - reducao), z1)),
        malha_bm.verts.new((cx + (lx - reducao), cy - (ly - reducao), z1)),
        malha_bm.verts.new((cx + (lx - reducao), cy + (ly - reducao), z1)),
        malha_bm.verts.new((cx - (lx - reducao), cy + (ly - reducao), z1)),
    ]
    malha_bm.faces.new(list(reversed(verts_base)))
    malha_bm.faces.new(verts_topo)
    for i in range(4):
        j = (i + 1) % 4
        malha_bm.faces.new([verts_base[i], verts_base[j], verts_topo[j], verts_topo[i]])
    return _vincular_objeto(nome, malha_bm)


def criar_cavidade_encaixe(nome, espec_encaixe, z_junta, apontar_cima=True):
    """Cria cavidade fêmea (com folga FDM) para receber a espiga de alinhamento."""
    cx = espec_encaixe["x"]
    cy = espec_encaixe["y"]
    folga = par.FOLGA_ENCAIXE
    lx = espec_encaixe["largura_x"] / 2.0 + folga
    ly = espec_encaixe["comprimento_y"] / 2.0 + folga
    profundidade = espec_encaixe["altura_z"] + 0.45

    if apontar_cima:
        z_min = z_junta - 0.5
        z_max = z_junta + profundidade
    else:
        z_min = z_junta - profundidade
        z_max = z_junta + 0.5

    return criar_retangulo_arredondado_xy(
        nome, cx - lx, cx + lx, cy - ly, cy + ly, 0.8 + folga * 0.5, z_min, z_max, segmentos_arco=4
    )


def criar_sapata_fria_iso518():
    """Cria sapata fria (Cold Shoe ISO 518) otimizada para impressão FDM na aba direita."""
    cx = par.SAPATA_CENTRO_X
    cy = par.SAPATA_CENTRO_Y
    comp = par.SAPATA_COMPRIMENTO
    y_min = cy - comp / 2.0
    y_max = cy + comp / 2.0

    meia_int = par.SAPATA_LARGURA_INTERNA / 2.0
    meia_ext = meia_int + par.SAPATA_ESPESSURA_PAREDE
    meia_abertura = par.SAPATA_ABERTURA_SUPERIOR / 2.0

    z_base_in = par.Z_TAMPA_SUP - 0.5
    z_piso_canal = par.Z_TAMPA_SUP + par.SAPATA_ALTURA_BASE
    z_teto_canal = z_piso_canal + par.SAPATA_ALTURA_CANAL
    z_topo = z_teto_canal + par.SAPATA_ESPESSURA_ABA

    # Perfil em C visto de trás (-Y): aberto para -Y, trilho interno para sapata padrão
    pontos_xz = [
        (cx - meia_ext, z_base_in),
        (cx + meia_ext, z_base_in),
        (cx + meia_ext, z_topo),
        (cx + meia_abertura, z_topo),
        (cx + meia_abertura, z_teto_canal),
        (cx + meia_int, z_teto_canal),
        (cx + meia_int, z_piso_canal),
        (cx - meia_int, z_piso_canal),
        (cx - meia_int, z_teto_canal),
        (cx - meia_abertura, z_teto_canal),
        (cx - meia_abertura, z_topo),
        (cx - meia_ext, z_topo),
    ]
    corpo_sapata = criar_prisma_perfil_xz("Sapata_Fria_Corpo", pontos_xz, 0.2, y_min, y_max, segmentos_arco=2)
    batente = criar_caixa(
        "Sapata_Fria_Batente",
        cx - meia_ext,
        cx + meia_ext,
        y_max - par.SAPATA_BATENTE_FRONTAL,
        y_max,
        z_base_in,
        z_topo,
    )
    aplicar_booleano(corpo_sapata, batente, operacao="UNION")
    return corpo_sapata


def _aplicar_furo_inferior_quarto(objeto_base):
    """Aplica o furo obrigatório 1/4"-20 com rasgo oblongo e rebaixo inferior (TODAS as versões)."""
    cx = par.X_EIXO_OPTICO
    cy = par.Y_EIXO_TRIPE
    rasgo = criar_rasgo_oblongo_z(
        "Corte_Rasgo_Quarto",
        cx,
        cy,
        par.RASGO_QUARTO_COMPRIMENTO_X,
        par.RASGO_QUARTO_LARGURA_Y,
        par.Z_BASE_INF - 1.0,
        par.Z_BASE_SUP + 1.0,
    )
    rebaixo = criar_retangulo_arredondado_xy(
        "Corte_Rebaixo_Quarto",
        cx - par.REBAIXO_QUARTO_X / 2.0,
        cx + par.REBAIXO_QUARTO_X / 2.0,
        cy - par.REBAIXO_QUARTO_Y / 2.0,
        cy + par.REBAIXO_QUARTO_Y / 2.0,
        par.REBAIXO_QUARTO_RAIO,
        par.Z_BASE_INF - 1.0,
        par.Z_BASE_INF + par.REBAIXO_QUARTO_PROFUNDIDADE,
    )
    recortar_objetos(objeto_base, [rasgo, rebaixo])


def construir_base_inferior(com_furos, tipo_junta, modo_inteirico):
    """Constrói a placa base inferior com recorte da bateria, alívio esquerdo e ressalto traseiro."""
    contorno_base = [
        (par.X_EXTERNO_ESQ, par.Y_TRASEIRO),
        (par.X_EXTERNO_DIR, par.Y_TRASEIRO),
        (par.X_EXTERNO_DIR, par.Y_FRONTAL_GRIP),
        (16.0, par.Y_FRONTAL_GRIP),
        (6.0, par.Y_FRONTAL_CORPO),
        (par.X_EXTERNO_ESQ, par.Y_FRONTAL_CORPO),
    ]
    raios_base = [0.0, 0.0, 2.0, 5.0, 5.0, 0.0]
    base = criar_prisma_poligono_arredondado(
        "Base_Inferior", contorno_base, raios_base, par.Z_BASE_INF, par.Z_BASE_SUP, segmentos_arco=8
    )

    # Ressalto traseiro anti-giro (penetra 0.5 mm na base para união perfeita)
    ressalto = criar_retangulo_arredondado_xy(
        "Ressalto_Traseiro_Base",
        par.RESSALTO_TRASEIRO_X_MIN,
        par.RESSALTO_TRASEIRO_X_MAX,
        par.Y_TRASEIRO,
        par.RESSALTO_TRASEIRO_Y_MAX,
        1.2,
        par.Z_BASE_SUP - 0.5,
        par.Z_BASE_SUP + par.RESSALTO_TRASEIRO_ALTURA,
        segmentos_arco=4,
    )
    aplicar_booleano(base, ressalto, operacao="UNION")

    # Recorte amplo da porta da bateria (NP-FZ100) e recorte esquerdo de alívio
    cortes = [
        criar_retangulo_arredondado_xy(
            "Corte_Porta_Bateria", 16.0, 58.0, -13.0, 31.0, 4.0, par.Z_BASE_INF - 1.0, par.Z_BASE_SUP + 1.0
        ),
        criar_retangulo_arredondado_xy(
            "Corte_Alivio_Esquerdo", -56.0, -30.0, -13.0, 13.0, 4.0, par.Z_BASE_INF - 1.0, par.Z_BASE_SUP + 1.0
        ),
    ]

    if not modo_inteirico and tipo_junta is not None:
        esp = par.ESPECIFICACOES_JUNTA[tipo_junta]
        # Espigas de alinhamento no topo da base (+Z)
        espigas = [
            criar_espiga_alinhamento("Espiga_Base_Esq", par.ENCAIXE_ESQ_INF, par.Z_BASE_SUP, apontar_cima=True),
            criar_espiga_alinhamento("Espiga_Base_Dir", par.ENCAIXE_DIR_INF, par.Z_BASE_SUP, apontar_cima=True),
        ]
        unir_objetos(base, espigas)

        # 4 furos passantes com escareado inferior para fixar as duas colunas
        for idx, pf in enumerate(par.PARAFUSOS_COLUNA_ESQ_INF + par.PARAFUSOS_COLUNA_DIR_INF):
            cortes.append(
                criar_cilindro_corte(
                    f"Corte_Passante_Base_{idx}",
                    (pf["x"], pf["y"], (par.Z_BASE_INF + par.Z_BASE_SUP) / 2.0),
                    esp["diametro_passante"],
                    par.ESPESSURA_BASE + 2.0,
                    eixo="Z",
                )
            )
            cortes.append(
                criar_cilindro_corte(
                    f"Corte_Escareado_Base_{idx}",
                    (pf["x"], pf["y"], (par.Z_BASE_INF - 1.0 + esp["profundidade_escareado"]) / 2.0),
                    esp["diametro_escareado"],
                    esp["profundidade_escareado"] + 1.0,
                    eixo="Z",
                )
            )

    recortar_objetos(base, cortes)

    if not modo_inteirico:
        _aplicar_furo_inferior_quarto(base)
        if com_furos:
            _aplicar_furos_m5_base(base)

    return base


def _aplicar_furos_m5_base(objeto_base):
    """Aplica furos M5 verticais e frontais da placa base."""
    cortes = []
    for idx, (fx, fy) in enumerate(par.FUROS_M5_BASE_VERTICAIS):
        cortes.append(
            criar_cilindro_corte(
                f"Corte_M5_Base_V_{idx}",
                (fx, fy, (par.Z_BASE_INF + par.Z_BASE_SUP) / 2.0),
                par.DIAMETRO_FURO_M5,
                par.ESPESSURA_BASE + 2.0,
                eixo="Z",
            )
        )
    for idx, (fx, fz) in enumerate(par.FUROS_M5_BASE_FRONTAIS):
        cortes.append(
            criar_cilindro_corte(
                f"Corte_M5_Base_F_{idx}",
                (fx, par.Y_FRONTAL_CORPO - 2.5, fz),
                par.DIAMETRO_FURO_M5,
                7.0,
                eixo="Y",
            )
        )
    recortar_objetos(objeto_base, cortes)


def _aplicar_junta_na_coluna(objeto_coluna, parafusos, z_junta, eh_inferior, tipo_junta):
    """Aplica furos piloto (rosca direta) ou furos + bolsos laterais de porca na coluna."""
    esp = par.ESPECIFICACOES_JUNTA[tipo_junta]
    cortes = []

    for idx, pf in enumerate(parafusos):
        px, py = pf["x"], pf["y"]
        dir_y = pf["direcao_entrada_y"]

        if esp["modo_fixacao"] == "rosca_direta":
            prof = esp["profundidade_piloto"]
            if eh_inferior:
                z_min = z_junta - 1.0
                z_max = z_junta + prof
            else:
                z_min = z_junta - prof
                z_max = z_junta + 1.0
            cortes.append(
                criar_cilindro_corte(
                    f"Corte_Piloto_{idx}",
                    (px, py, (z_min + z_max) / 2.0),
                    esp["diametro_piloto"],
                    z_max - z_min,
                    eixo="Z",
                )
            )
        else:
            dist = esp["distancia_porca_junta"]
            z_porca = (z_junta + dist) if eh_inferior else (z_junta - dist)
            passagem_extra = 4.0
            if eh_inferior:
                z_min = z_junta - 1.0
                z_max = z_porca + esp["altura_porca"] / 2.0 + passagem_extra
            else:
                z_min = z_porca - esp["altura_porca"] / 2.0 - passagem_extra
                z_max = z_junta + 1.0

            cortes.append(
                criar_cilindro_corte(
                    f"Corte_Passante_Porca_{idx}",
                    (px, py, (z_min + z_max) / 2.0),
                    esp["diametro_passante"],
                    z_max - z_min,
                    eixo="Z",
                )
            )
            y_saida = (par.Y_FRONTAL_COLUNA_DIR_BASE + 2.0) if (px > 0 and eh_inferior and dir_y > 0) else (
                (par.Y_FRONTAL_COLUNA_DIR_TOPO + 2.0) if (px > 0 and not eh_inferior and dir_y > 0) else (
                    (par.Y_FRONTAL_CORPO + 2.0) if dir_y > 0 else (par.Y_TRASEIRO - 2.0)
                )
            )
            cortes.append(
                criar_bolso_porca_sextavada(
                    f"Corte_Bolso_Porca_{idx}",
                    px,
                    py,
                    z_porca,
                    esp["largura_porca"],
                    esp["altura_porca"],
                    dir_y,
                    y_saida,
                )
            )

    recortar_objetos(objeto_coluna, cortes)


def construir_coluna_esquerda(com_furos, tipo_junta, modo_inteirico):
    """Constrói a coluna esquerda com janela ampla de acesso às portas HDMI/USB/Mic."""
    z_min = par.Z_BASE_SUP - (0.3 if modo_inteirico else 0.0)
    z_max = par.Z_TAMPA_INF + (0.3 if modo_inteirico else 0.0)
    perfil_yz = [
        (par.Y_TRASEIRO, z_min),
        (par.Y_FRONTAL_CORPO, z_min),
        (par.Y_FRONTAL_CORPO, z_max),
        (par.Y_TRASEIRO, z_max),
    ]
    raios = [0.0, 0.0, 0.0, 0.0] if not modo_inteirico else [0.0, 0.0, 0.0, 0.0]
    coluna = criar_prisma_perfil_yz(
        "Coluna_Esquerda_Portas",
        perfil_yz,
        raios,
        par.X_EXTERNO_ESQ,
        par.X_INTERNO_ESQ,
        segmentos_arco=6,
    )

    # Janela de portas HDMI / USB-C / Microfone / Fone
    janela = criar_prisma_perfil_yz(
        "Corte_Janela_Portas",
        [(-15.0, 25.0), (6.0, 25.0), (6.0, 79.0), (-15.0, 79.0)],
        4.0,
        par.X_EXTERNO_ESQ - 1.0,
        par.X_INTERNO_ESQ + 1.0,
        segmentos_arco=8,
    )
    aplicar_booleano(coluna, janela, operacao="DIFFERENCE")

    if not modo_inteirico and tipo_junta is not None:
        # Espiga superior apontando para cima (+Z) com chanfro leve
        espiga_sup = criar_espiga_alinhamento(
            "Espiga_ColEsq_Sup", par.ENCAIXE_ESQ_SUP, par.Z_TAMPA_INF, apontar_cima=True, chanfrada=True
        )
        aplicar_booleano(coluna, espiga_sup, operacao="UNION")

        # Cavidade inferior para receber espiga da base
        cavidade_inf = criar_cavidade_encaixe(
            "Cavidade_ColEsq_Inf", par.ENCAIXE_ESQ_INF, par.Z_BASE_SUP, apontar_cima=True
        )
        aplicar_booleano(coluna, cavidade_inf, operacao="DIFFERENCE")

        _aplicar_junta_na_coluna(coluna, par.PARAFUSOS_COLUNA_ESQ_INF, par.Z_BASE_SUP, True, tipo_junta)
        _aplicar_junta_na_coluna(coluna, par.PARAFUSOS_COLUNA_ESQ_SUP, par.Z_TAMPA_INF, False, tipo_junta)

    if not modo_inteirico and com_furos:
        _aplicar_furos_m5_coluna_esquerda(coluna)

    return coluna


def _aplicar_furos_m5_coluna_esquerda(objeto_coluna):
    """Aplica furos M5 laterais da coluna esquerda (pilar dianteiro e faixa inferior)."""
    cortes = []
    for idx, (fy, fz) in enumerate(par.FUROS_M5_COLUNA_ESQ_PILAR + par.FUROS_M5_COLUNA_ESQ_EXTRA):
        cortes.append(
            criar_cilindro_corte(
                f"Corte_M5_ColEsq_{idx}",
                (par.X_CENTRO_COLUNA_ESQ, fy, fz),
                par.DIAMETRO_FURO_M5,
                par.ESPESSURA_COLUNA + 2.0,
                eixo="X",
            )
        )
    recortar_objetos(objeto_coluna, cortes)


def construir_coluna_direita(com_furos, tipo_junta, modo_inteirico):
    """Constrói a coluna direita com recorte côncavo ergonômico para o grip da câmera."""
    z_min = par.Z_BASE_SUP - (0.3 if modo_inteirico else 0.0)
    z_max = par.Z_TAMPA_INF + (0.3 if modo_inteirico else 0.0)
    perfil_yz = [
        (par.Y_TRASEIRO, z_min),
        (par.Y_FRONTAL_COLUNA_DIR_BASE, z_min),
        (par.Y_FRONTAL_COLUNA_DIR_BASE, 34.0),
        (9.0, 44.0),
        (9.0, 70.0),
        (par.Y_FRONTAL_COLUNA_DIR_TOPO, 78.0),
        (par.Y_FRONTAL_COLUNA_DIR_TOPO, z_max),
        (par.Y_TRASEIRO, z_max),
    ]
    raios = [0.0, 0.0, 4.0, 5.0, 5.0, 4.0, 0.0, 0.0]
    coluna = criar_prisma_perfil_yz(
        "Coluna_Direita_Grip",
        perfil_yz,
        raios,
        par.X_INTERNO_DIR,
        par.X_EXTERNO_DIR,
        segmentos_arco=8,
    )

    if not modo_inteirico and tipo_junta is not None:
        espiga_sup = criar_espiga_alinhamento(
            "Espiga_ColDir_Sup", par.ENCAIXE_DIR_SUP, par.Z_TAMPA_INF, apontar_cima=True, chanfrada=True
        )
        aplicar_booleano(coluna, espiga_sup, operacao="UNION")

        cavidade_inf = criar_cavidade_encaixe(
            "Cavidade_ColDir_Inf", par.ENCAIXE_DIR_INF, par.Z_BASE_SUP, apontar_cima=True
        )
        aplicar_booleano(coluna, cavidade_inf, operacao="DIFFERENCE")

        _aplicar_junta_na_coluna(coluna, par.PARAFUSOS_COLUNA_DIR_INF, par.Z_BASE_SUP, True, tipo_junta)
        _aplicar_junta_na_coluna(coluna, par.PARAFUSOS_COLUNA_DIR_SUP, par.Z_TAMPA_INF, False, tipo_junta)

    if not modo_inteirico and com_furos:
        _aplicar_furos_m5_coluna_direita(coluna)

    return coluna


def _aplicar_furos_m5_coluna_direita(objeto_coluna):
    """Aplica furos M5 na base larga e na coluna central do lado do grip."""
    cortes = []
    for idx, (fy, fz) in enumerate(par.FUROS_M5_COLUNA_DIR_GRADE + par.FUROS_M5_COLUNA_DIR_MEIO):
        cortes.append(
            criar_cilindro_corte(
                f"Corte_M5_ColDir_{idx}",
                (par.X_CENTRO_COLUNA_DIR, fy, fz),
                par.DIAMETRO_FURO_M5,
                par.ESPESSURA_COLUNA + 2.0,
                eixo="X",
            )
        )
    recortar_objetos(objeto_coluna, cortes)


def construir_tampa_superior(com_furos, tipo_junta, modo_inteirico):
    """Constrói a tampa superior em ponte U deixando EVF, hot shoe e disparador livres."""
    contorno_tampa = [
        (par.X_EXTERNO_ESQ, par.Y_TRASEIRO),
        (-50.0, par.Y_TRASEIRO),
        (-50.0, 4.0),
        (32.0, 4.0),
        (32.0, par.Y_TRASEIRO),
        (par.X_EXTERNO_DIR, par.Y_TRASEIRO),
        (par.X_EXTERNO_DIR, 15.0),
        (32.0, 15.0),
        (32.0, 26.0),
        (-50.0, 26.0),
        (-50.0, 21.0),
        (par.X_EXTERNO_ESQ, 21.0),
    ]
    raios_tampa = [0.0, 3.0, 4.0, 4.0, 3.0, 0.0, 0.0, 3.0, 4.0, 4.0, 2.0, 0.0]
    tampa = criar_prisma_poligono_arredondado(
        "Tampa_Superior", contorno_tampa, raios_tampa, par.Z_TAMPA_INF, par.Z_TAMPA_SUP, segmentos_arco=8
    )

    if not modo_inteirico and tipo_junta is not None:
        cortes = [
            criar_cavidade_encaixe("Cavidade_Tampa_Esq", par.ENCAIXE_ESQ_SUP, par.Z_TAMPA_INF, apontar_cima=True),
            criar_cavidade_encaixe("Cavidade_Tampa_Dir", par.ENCAIXE_DIR_SUP, par.Z_TAMPA_INF, apontar_cima=True),
        ]
        esp = par.ESPECIFICACOES_JUNTA[tipo_junta]
        for idx, pf in enumerate(par.PARAFUSOS_COLUNA_ESQ_SUP + par.PARAFUSOS_COLUNA_DIR_SUP):
            cortes.append(
                criar_cilindro_corte(
                    f"Corte_Passante_Tampa_{idx}",
                    (pf["x"], pf["y"], (par.Z_TAMPA_INF + par.Z_TAMPA_SUP) / 2.0),
                    esp["diametro_passante"],
                    par.ESPESSURA_TAMPA + 2.0,
                    eixo="Z",
                )
            )
            z_esc_min = par.Z_TAMPA_SUP - esp["profundidade_escareado"]
            z_esc_max = par.Z_TAMPA_SUP + 1.0
            cortes.append(
                criar_cilindro_corte(
                    f"Corte_Escareado_Tampa_{idx}",
                    (pf["x"], pf["y"], (z_esc_min + z_esc_max) / 2.0),
                    esp["diametro_escareado"],
                    z_esc_max - z_esc_min,
                    eixo="Z",
                )
            )
        recortar_objetos(tampa, cortes)

    if not modo_inteirico and com_furos:
        _aplicar_furos_e_sapata_tampa(tampa)

    return tampa


def _aplicar_furos_e_sapata_tampa(objeto_tampa):
    """Aplica handle central 3/8"+ARRI, furos M5 frontais/superiores e sapata fria ISO 518."""
    # Adiciona sapata fria antes dos furos para manter união limpa
    sapata = criar_sapata_fria_iso518()
    aplicar_booleano(objeto_tampa, sapata, operacao="UNION")

    cortes = []
    # Furo central 3/8"-16 do handle (mantido no tamanho original!)
    cortes.append(
        criar_cilindro_corte(
            "Corte_Handle_3_8",
            (par.X_FURO_HANDLE, par.Y_FURO_HANDLE, (par.Z_TAMPA_INF + par.Z_TAMPA_SUP) / 2.0),
            par.DIAMETRO_FURO_HANDLE,
            par.ESPESSURA_TAMPA + 2.0,
            eixo="Z",
        )
    )
    # 2 furos guia anti-giro ARRI (espaçamento 15 mm centro-a-centro)
    for lado, sinal in [("Esq", -1.0), ("Dir", 1.0)]:
        z_ini = par.Z_TAMPA_SUP - par.PROFUNDIDADE_PINO_ARRI
        z_fim = par.Z_TAMPA_SUP + 1.0
        cortes.append(
            criar_cilindro_corte(
                f"Corte_ARRI_{lado}",
                (
                    par.X_FURO_HANDLE + sinal * (par.ESPACAMENTO_PINOS_ARRI / 2.0),
                    par.Y_FURO_HANDLE,
                    (z_ini + z_fim) / 2.0,
                ),
                par.DIAMETRO_PINO_ARRI,
                z_fim - z_ini,
                eixo="Z",
            )
        )

    # 5 furos M5 horizontais na testa frontal (profundidade controlada para não invadir o handle)
    prof_f = par.PROFUNDIDADE_M5_TAMPA_FRONTAL
    for idx, (fx, fz) in enumerate(par.FUROS_M5_TAMPA_FRONTAIS):
        y_ini = 26.0 - prof_f
        y_fim = 27.0
        cortes.append(
            criar_cilindro_corte(
                f"Corte_M5_Tampa_F_{idx}",
                (fx, (y_ini + y_fim) / 2.0, fz),
                par.DIAMETRO_FURO_M5,
                y_fim - y_ini,
                eixo="Y",
            )
        )

    # Furos M5 verticais no topo da ponte e aba esquerda
    for idx, (fx, fy) in enumerate(par.FUROS_M5_TAMPA_VERTICAIS):
        cortes.append(
            criar_cilindro_corte(
                f"Corte_M5_Tampa_V_{idx}",
                (fx, fy, (par.Z_TAMPA_INF + par.Z_TAMPA_SUP) / 2.0),
                par.DIAMETRO_FURO_M5,
                par.ESPESSURA_TAMPA + 2.0,
                eixo="Z",
            )
        )

    recortar_objetos(objeto_tampa, cortes)


def construir_gaiola_inteirica(com_furos):
    """Constrói a gaiola em peça única inteiriça (4 partes fundidas antes das furações)."""
    base = construir_base_inferior(com_furos=False, tipo_junta=None, modo_inteirico=True)
    col_esq = construir_coluna_esquerda(com_furos=False, tipo_junta=None, modo_inteirico=True)
    col_dir = construir_coluna_direita(com_furos=False, tipo_junta=None, modo_inteirico=True)
    tampa = construir_tampa_superior(com_furos=False, tipo_junta=None, modo_inteirico=True)

    base.name = "Gaiola_Inteirica"
    unir_objetos(base, [col_esq, col_dir, tampa])

    _aplicar_furo_inferior_quarto(base)
    if com_furos:
        _aplicar_furos_m5_base(base)
        _aplicar_furos_m5_coluna_esquerda(base)
        _aplicar_furos_m5_coluna_direita(base)
        _aplicar_furos_e_sapata_tampa(base)

    return base


def construir_camera_referencia_a7iii(colecao):
    """Cria envelope geométrico 1:1 simplificado da Sony Alpha A7 III para inspeção de folgas."""
    objetos = []
    # Corpo principal (126.9 mm largura × 41 mm profundidade × 81 mm altura sobre a base)
    corpo = criar_retangulo_arredondado_xy(
        "Ref_Corpo_A7III", -63.45, 63.45, -18.0, 21.0, 4.0, par.Z_BASE_SUP + 0.5, par.Z_BASE_SUP + 78.0, colecao=colecao
    )
    # Grip direito avançando até Y=+35 mm
    grip = criar_retangulo_arredondado_xy(
        "Ref_Grip_A7III", 20.0, 63.0, 8.0, 35.0, 9.0, par.Z_BASE_SUP + 0.5, par.Z_BASE_SUP + 74.0, colecao=colecao
    )
    # Calombo do EVF e hot shoe da câmera (livre no vão traseiro da tampa!)
    evf = criar_retangulo_arredondado_xy(
        "Ref_EVF_HotShoe_A7III", -30.0, 10.0, -24.0, 2.0, 4.0, par.Z_BASE_SUP + 77.0, par.Z_BASE_SUP + 95.6, colecao=colecao
    )
    # Baioneta frontal da lente Sony E-mount centrada no eixo óptico
    baioneta = criar_cilindro_corte(
        "Ref_Baioneta_Lente_A7III",
        (par.X_EIXO_OPTICO, 25.0, par.Z_BASE_SUP + 40.0),
        46.1,
        10.0,
        eixo="Y",
        segmentos=36,
        colecao=colecao,
    )
    # Indicação da porta da bateria no fundo
    bateria = criar_retangulo_arredondado_xy(
        "Ref_Porta_Bateria_A7III", 21.0, 54.0, -9.0, 24.0, 2.0, par.Z_BASE_SUP - 0.5, par.Z_BASE_SUP + 2.0, colecao=colecao
    )
    objetos.extend([corpo, grip, evf, baioneta, bateria])
    return objetos


def construir_ferragens_guia(tipo_junta, colecao):
    """Cria representação visual dos parafusos e porcas reais nas posições de montagem."""
    objetos = []
    # Parafuso inferior 1/4"-20 (sempre presente como guia)
    paraf_quarto = criar_cilindro_corte(
        "Guia_Parafuso_1_4_Corpo",
        (par.X_EIXO_OPTICO, par.Y_EIXO_TRIPE, 10.0),
        6.35,
        10.0,
        eixo="Z",
        segmentos=24,
        colecao=colecao,
    )
    cab_quarto = criar_cilindro_corte(
        "Guia_Parafuso_1_4_Cabeca",
        (par.X_EIXO_OPTICO, par.Y_EIXO_TRIPE, 3.2),
        12.0,
        4.2,
        eixo="Z",
        segmentos=24,
        colecao=colecao,
    )
    objetos.extend([paraf_quarto, cab_quarto])

    if tipo_junta is None:
        return objetos

    esp = par.ESPECIFICACOES_JUNTA[tipo_junta]
    grupos = [
        ("Inf", par.PARAFUSOS_COLUNA_ESQ_INF + par.PARAFUSOS_COLUNA_DIR_INF, par.Z_BASE_INF, par.Z_BASE_SUP, 1.0),
        ("Sup", par.PARAFUSOS_COLUNA_ESQ_SUP + par.PARAFUSOS_COLUNA_DIR_SUP, par.Z_TAMPA_SUP, par.Z_TAMPA_INF, -1.0),
    ]
    for rotulo, lista_pf, z_cabeca, z_junta, sentido in grupos:
        for idx, pf in enumerate(lista_pf):
            px, py = pf["x"], pf["y"]
            z_haste_fim = z_cabeca + sentido * (esp["comprimento_parafuso"] + esp["profundidade_escareado"] * 0.5)
            haste = criar_cilindro_corte(
                f"Guia_Parafuso_{rotulo}_{idx}",
                (px, py, (z_cabeca + z_haste_fim) / 2.0),
                esp["diametro_passante"] - 0.3,
                abs(z_haste_fim - z_cabeca),
                eixo="Z",
                segmentos=16,
                colecao=colecao,
            )
            z_cab_centro = z_cabeca + sentido * (esp["profundidade_escareado"] / 2.0)
            cabeca = criar_cilindro_corte(
                f"Guia_Cabeca_{rotulo}_{idx}",
                (px, py, z_cab_centro),
                esp["diametro_escareado"] - 0.6,
                esp["profundidade_escareado"] - 0.5,
                eixo="Z",
                segmentos=20,
                colecao=colecao,
            )
            objetos.extend([haste, cabeca])

            if esp["modo_fixacao"] == "porca_sextavada":
                z_porca = z_junta + sentido * esp["distancia_porca_junta"]
                porca = criar_cilindro_corte(
                    f"Guia_Porca_{rotulo}_{idx}",
                    (px, py, z_porca),
                    esp["largura_porca"] / math.cos(math.pi / 6.0) - 0.3,
                    esp["altura_porca"] - 0.4,
                    eixo="Z",
                    segmentos=6,
                    colecao=colecao,
                )
                objetos.append(porca)

    return objetos


def _apoiar_em_z_zero(objeto, centro_x_alvo, centro_y_alvo):
    """Translada objeto para ficar com a face inferior exatamente em Z=0 no XY desejado."""
    bpy.context.view_layer.update()
    coords = [objeto.matrix_world @ Vector(c) for c in objeto.bound_box]
    min_x = min(v.x for v in coords)
    max_x = max(v.x for v in coords)
    min_y = min(v.y for v in coords)
    max_y = max(v.y for v in coords)
    min_z = min(v.z for v in coords)
    objeto.location.x += centro_x_alvo - (min_x + max_x) / 2.0
    objeto.location.y += centro_y_alvo - (min_y + max_y) / 2.0
    objeto.location.z -= min_z
    bpy.context.view_layer.update()


def criar_copias_mesa_impressao(lista_pecas_montadas, colecao_mesa):
    """Duplica e orienta as peças planas sobre Z=0 na coleção 02_Mesa_Impressao."""
    copias = []
    if len(lista_pecas_montadas) == 1:
        copia = lista_pecas_montadas[0].copy()
        copia.data = lista_pecas_montadas[0].data.copy()
        copia.name = f"{lista_pecas_montadas[0].name}_Impressao"
        colecao_mesa.objects.link(copia)
        _apoiar_em_z_zero(copia, 0.0, 0.0)
        copias.append(copia)
        return copias

    posicoes_alvo = {
        "Base_Inferior": (0.0, -45.0, (0.0, 0.0, 0.0)),
        "Tampa_Superior": (0.0, 45.0, (0.0, 0.0, 0.0)),
        "Coluna_Esquerda_Portas": (-130.0, 0.0, (0.0, math.pi / 2.0, 0.0)),
        "Coluna_Direita_Grip": (130.0, 0.0, (0.0, -math.pi / 2.0, 0.0)),
    }
    for peca in lista_pecas_montadas:
        copia = peca.copy()
        copia.data = peca.data.copy()
        copia.name = f"{peca.name}_Impressao"
        colecao_mesa.objects.link(copia)
        cx, cy, rot = posicoes_alvo.get(peca.name, (0.0, 0.0, (0.0, 0.0, 0.0)))
        copia.rotation_euler = rot
        bpy.context.view_layer.update()
        _apoiar_em_z_zero(copia, cx, cy)
        # Aplica rotação e translação para o STL sair exatamente na posição plana
        bpy.ops.object.select_all(action="DESELECT")
        copia.select_set(True)
        bpy.context.view_layer.objects.active = copia
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        copias.append(copia)

    return copias
