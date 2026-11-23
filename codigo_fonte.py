""" SIGIC: Sistema Inteligente de Gerenciamento da Infraestrutura da Colônia (missão Aurora Siger).
 A colônia é representada como um GRAFO: cada módulo (habitação, centro de controle, armazenamento de
 energia...) é um vértice e cada cabo de energia entre dois módulos é uma aresta com pesos
 (distância, perda de energia e tempo de transmissão).
 Sobre o grafo, o sistema executa BFS, DFS e Dijkstra, procura conexões críticas, otimiza rotas,
 simula falhas e escassez de energia, aplica uma modelagem matemática e gera uma análise de
 sustentabilidade e governança (ESG).

 Como executar:  python codigo_fonte.py
 Os dados ficam na pasta arquivos_auxiliares/ (modulos.csv e conexoes.csv).
 Usa apenas Python básico: funções, laços, condicionais, listas, matrizes, tuplas e dicionários.
 Os únicos módulos importados são 'math' (exponencial e raiz) e 'os' (achar a pasta dos dados). """

import math
import os

# ======================================================================================
# SEÇÃO 1: constantes e leitura dos arquivos
# ======================================================================================

# Os caminhos são calculados a partir deste arquivo, então o programa roda de qualquer pasta
PASTA = os.path.dirname(os.path.abspath(__file__))
CAMINHO_MODULOS = os.path.join(PASTA, "arquivos_auxiliares", "modulos.csv")
CAMINHO_CONEXOES = os.path.join(PASTA, "arquivos_auxiliares", "conexoes.csv")

# Situações possíveis de um módulo. Em manutenção, o módulo está desligado e não repassa energia.
STATUS_VALIDOS = ["ativo", "alerta", "manutencao"]
NOMES_STATUS = {"ativo": "ATIVO", "alerta": "EM ALERTA", "manutencao": "EM MANUTENÇÃO"}

# Tipos de cabo e o coeficiente de perda de cada um (fração de energia perdida por metro).
# O cabo principal é mais grosso, portanto perde menos que o secundário.
COEFICIENTE_PERDA = {"principal": 0.00018, "secundario": 0.00035}

# Critérios de peso das conexões. Cada aresta guarda uma tupla (distância, perda, tempo).
CRITERIOS = ["distancia", "perda", "tempo"]
POSICAO_CRITERIO = {"distancia": 0, "perda": 1, "tempo": 2}
NOMES_CRITERIO = {
    "distancia": "menor distância (m)",
    "perda": "menor perda de energia",
    "tempo": "menor tempo de transmissão (ms)",
}

INFINITO = 1000000000.0  # distância de quem ainda não foi alcançado

# Posições das informações fixas de cada módulo, guardadas em uma tupla (nome, tipo, x, y)
NOME = 0
TIPO = 1
POS_X = 2
POS_Y = 3

# Constantes da modelagem do consumo: C(m) = BASE + POR_MODULO * m + ESCALA * m^2 (em kW)
CONSUMO_BASE_KW = 36.0
CONSUMO_POR_MODULO_KW = 12.3
CONSUMO_ESCALA_KW = 0.25

# Pesos do índice de criticidade de cada módulo (somam 1)
PESO_PRIORIDADE = 0.5
PESO_CONEXOES = 0.3
PESO_COMUNICACAO = 0.2


def ler_linhas(caminho):
    """ PROTÓTIPO: ler_linhas(caminho: str): list[str]
    Lê um arquivo de texto e devolve uma lista com uma string por linha. """

    with open(caminho, encoding="utf-8") as arquivo:
        return arquivo.read().splitlines()


def eh_numero(texto, aceita_negativo):
    """ PROTÓTIPO: eh_numero(texto: str, aceita_negativo: bool): bool
    Diz se o texto é um número simples, como 12, 3.5 ou (se permitido) -230. """

    if aceita_negativo and texto.startswith("-"):
        texto = texto.replace("-", "", 1)
    partes = texto.split(".")
    if texto == "" or len(partes) > 2:
        return False
    for parte in partes:
        if not parte.isdigit():
            return False
    return True


def validar_linha_modulo(campos, codigos_vistos):
    """ PROTÓTIPO: validar_linha_modulo(campos: list[str], codigos_vistos: list[str]): list[str]
    Confere uma linha do modulos.csv e devolve a lista de erros (vazia = linha correta). """

    erros = []
    if len(campos) != 11:
        return ["quantidade de campos incorreta (esperado 11)"]
    if campos[0] == "":
        erros.append("código ausente")
    elif campos[0] in codigos_vistos:
        erros.append("código repetido")
    if campos[1] == "" or campos[2] == "":
        erros.append("nome ou tipo ausente")
    if not eh_numero(campos[3], True) or not eh_numero(campos[4], True):
        erros.append("posição (x, y) inválida")
    for posicao in range(5, 10):
        if not eh_numero(campos[posicao], False):
            erros.append("valor numérico inválido na coluna " + str(posicao + 1))
    if eh_numero(campos[7], False) and (float(campos[7]) < 1 or float(campos[7]) > 5):
        erros.append("prioridade deve estar entre 1 e 5")
    if campos[10] not in STATUS_VALIDOS:
        erros.append("status desconhecido: '" + campos[10] + "'")
    return erros


def validar_linha_conexao(campos, modulos, conexoes_vistas):
    """ PROTÓTIPO: validar_linha_conexao(campos: list[str], modulos: dict, conexoes_vistas: list[tuple]): list[str]
    Confere uma linha do conexoes.csv (origem;destino;distancia_m;tipo;tempo_ms). """

    erros = []
    if len(campos) != 5:
        return ["quantidade de campos incorreta (esperado 5)"]
    if campos[0] not in modulos or campos[1] not in modulos:
        erros.append("módulo inexistente na conexão")
    elif campos[0] == campos[1]:
        erros.append("um módulo não pode se conectar a ele mesmo")
    elif (campos[0], campos[1]) in conexoes_vistas or (campos[1], campos[0]) in conexoes_vistas:
        erros.append("conexão repetida")
    if not eh_numero(campos[2], False) or not eh_numero(campos[4], False):
        erros.append("distância ou tempo inválido")
    elif float(campos[2]) <= 0:
        erros.append("a distância precisa ser maior que zero")
    if campos[3] not in COEFICIENTE_PERDA:
        erros.append("tipo de cabo desconhecido: '" + campos[3] + "'")
    return erros


def carregar_modulos(caminho):
    """ PROTÓTIPO: carregar_modulos(caminho: str): tuple[dict, list[str], list[str]]
    Lê o modulos.csv. Devolve (módulos, ordem dos códigos, erros). Cada módulo é um dicionário:
    'fixos' guarda a tupla (nome, tipo, x, y) e as demais chaves guardam os dados operacionais. """

    modulos = {}
    ordem = []
    erros = []
    linhas = ler_linhas(caminho)
    for posicao in range(1, len(linhas)):  # a linha 0 é o cabeçalho
        if linhas[posicao].strip() == "":
            continue
        campos = linhas[posicao].split(";")
        for i in range(len(campos)):
            campos[i] = campos[i].strip()
        problemas = validar_linha_modulo(campos, ordem)
        if len(problemas) > 0:
            erros.append("modulos.csv linha " + str(posicao + 1) + ": " + "; ".join(problemas))
            continue
        modulos[campos[0]] = {
            "fixos": (campos[1], campos[2], float(campos[3]), float(campos[4])),
            "consumo": float(campos[5]),
            "geracao": float(campos[6]),
            "prioridade": int(float(campos[7])),
            "capacidade": float(campos[8]),
            "comunicacao": float(campos[9]),
            "status": campos[10],
        }
        ordem.append(campos[0])
    return modulos, ordem, erros


def carregar_conexoes(caminho, modulos):
    """ PROTÓTIPO: carregar_conexoes(caminho: str, modulos: dict): tuple[list[tuple], list[str]]
    Lê o conexoes.csv. Cada conexão vira uma tupla (origem, destino, distância, tipo, tempo). """

    arestas = []
    erros = []
    vistas = []
    linhas = ler_linhas(caminho)
    for posicao in range(1, len(linhas)):
        if linhas[posicao].strip() == "":
            continue
        campos = linhas[posicao].split(";")
        for i in range(len(campos)):
            campos[i] = campos[i].strip()
        problemas = validar_linha_conexao(campos, modulos, vistas)
        if len(problemas) > 0:
            erros.append("conexoes.csv linha " + str(posicao + 1) + ": " + "; ".join(problemas))
            continue
        arestas.append((campos[0], campos[1], float(campos[2]), campos[3], float(campos[4])))
        vistas.append((campos[0], campos[1]))
    return arestas, erros


# ======================================================================================
# SEÇÃO 2: a rede (lista de adjacência e matriz), visualização e consulta de módulos
# ======================================================================================

def formatar(valor, casas):
    """ PROTÓTIPO: formatar(valor: float, casas: int): str
    Escreve o número com vírgula decimal, como se usa no Brasil. """

    return f"{valor:.{casas}f}".replace(".", ",")


def titulo(texto):
    """ PROTÓTIPO: titulo(texto: str): None
    Imprime o título de cada parte entre linhas, para separar as seções na tela. """

    print()
    print("=" * 66)
    print(texto)
    print("=" * 66)


def montar_adjacencia(ordem, arestas):
    """ PROTÓTIPO: montar_adjacencia(ordem: list[str], arestas: list[tuple]): dict
    Monta a LISTA DE ADJACÊNCIA: para cada módulo, um dicionário {vizinho: (distância, perda, tempo)}.
    A perda de uma conexão é coeficiente x distância: somar perdas ao longo de um caminho dá o
    expoente da perda total, e por isso o Dijkstra pode minimizá-la como minimiza a distância. """

    adjacencia = {}
    for codigo in ordem:
        adjacencia[codigo] = {}
    for aresta in arestas:
        origem, destino, distancia, tipo, tempo = aresta  # desempacotando a tupla
        perda = COEFICIENTE_PERDA[tipo] * distancia
        peso = (distancia, perda, tempo)
        adjacencia[origem][destino] = peso
        adjacencia[destino][origem] = peso
    return adjacencia


def criar_rede(modulos, ordem, arestas):
    """ PROTÓTIPO: criar_rede(modulos: dict, ordem: list[str], arestas: list[tuple]): dict
    Reúne tudo no dicionário 'rede', que as demais funções recebem: módulos, ordem dos códigos,
    conexões, lista de adjacência e o registro de decisões automáticas (usado na governança). """

    return {
        "modulos": modulos,
        "ordem": ordem,
        "arestas": arestas,
        "adjacencia": montar_adjacencia(ordem, arestas),
        "registro": [],
    }


def carregar_rede():
    """ PROTÓTIPO: carregar_rede(): tuple[dict | None, list[str]]
    Lê os dois arquivos e devolve (rede, erros). Se um arquivo não existir, a rede é None. """

    if not os.path.exists(CAMINHO_MODULOS) or not os.path.exists(CAMINHO_CONEXOES):
        return None, ["arquivos de dados não encontrados na pasta arquivos_auxiliares/"]
    modulos, ordem, erros_modulos = carregar_modulos(CAMINHO_MODULOS)
    arestas, erros_conexoes = carregar_conexoes(CAMINHO_CONEXOES, modulos)
    return criar_rede(modulos, ordem, arestas), erros_modulos + erros_conexoes


def nome_do(rede, codigo):
    """ PROTÓTIPO: nome_do(rede: dict, codigo: str): str
    Devolve o nome completo do módulo a partir do código. """

    return rede["modulos"][codigo]["fixos"][NOME]


def montar_matriz(rede, criterio):
    """ PROTÓTIPO: montar_matriz(rede: dict, criterio: str): list[list]
    Monta a MATRIZ DE ADJACÊNCIA (lista de listas) com o peso escolhido. Onde não há cabo, guarda None. """

    posicao = POSICAO_CRITERIO[criterio]
    matriz = []
    for linha_codigo in rede["ordem"]:
        linha = []
        for coluna_codigo in rede["ordem"]:
            if coluna_codigo in rede["adjacencia"][linha_codigo]:
                linha.append(rede["adjacencia"][linha_codigo][coluna_codigo][posicao])
            else:
                linha.append(None)
        matriz.append(linha)
    return matriz


def grau(rede, codigo):
    """ PROTÓTIPO: grau(rede: dict, codigo: str): int
    Número de conexões do módulo. """

    return len(rede["adjacencia"][codigo])


def ordenar(lista, posicao, decrescente):
    """ PROTÓTIPO: ordenar(lista: list[tuple], posicao: int, decrescente: bool): list[tuple]
    Ordena uma lista de tuplas pelo valor da posição indicada (ordenação por seleção).
    Quem está empatado mantém a ordem original. """

    restantes = []
    for item in lista:
        restantes.append(item)
    resultado = []
    while len(restantes) > 0:
        melhor = 0
        for i in range(1, len(restantes)):
            if decrescente and restantes[i][posicao] > restantes[melhor][posicao]:
                melhor = i
            if not decrescente and restantes[i][posicao] < restantes[melhor][posicao]:
                melhor = i
        resultado.append(restantes.pop(melhor))
    return resultado


def mostrar_lista_adjacencia(rede):
    """ PROTÓTIPO: mostrar_lista_adjacencia(rede: dict): None
    Mostra, para cada módulo, com quem ele se conecta e a que distância. """

    print("LISTA DE ADJACÊNCIA (módulo -> vizinho e distância em metros)")
    for codigo in rede["ordem"]:
        vizinhos = ""
        for vizinho in rede["ordem"]:
            if vizinho in rede["adjacencia"][codigo]:
                distancia = rede["adjacencia"][codigo][vizinho][0]
                vizinhos = vizinhos + vizinho + " (" + formatar(distancia, 0) + " m)  "
        print(f"  {codigo} - {nome_do(rede, codigo):<26} -> {vizinhos}")


def mostrar_matriz(rede, criterio):
    """ PROTÓTIPO: mostrar_matriz(rede: dict, criterio: str): None
    Imprime a matriz de adjacência. O ponto indica que não há cabo direto entre os módulos. """

    print("MATRIZ DE ADJACÊNCIA - " + NOMES_CRITERIO[criterio])
    matriz = montar_matriz(rede, criterio)
    cabecalho = "      "
    for codigo in rede["ordem"]:
        cabecalho = cabecalho + f"{codigo:>7}"
    print(cabecalho)
    for i in range(len(matriz)):
        linha = f"  {rede['ordem'][i]}  "
        for valor in matriz[i]:
            if valor is None:
                linha = linha + f"{'.':>7}"
            else:
                linha = linha + f"{formatar(valor, 2 if criterio == 'perda' else 1):>7}"
        print(linha)


def mostrar_conexoes(rede):
    """ PROTÓTIPO: mostrar_conexoes(rede: dict): None
    Tabela com as conexões e seus três pesos. """

    print("CONEXÕES (cabos de energia)")
    print(f"  {'ORIGEM':<8}{'DESTINO':<9}{'TIPO':<13}{'DIST (m)':>9}{'PERDA (%)':>11}{'TEMPO (ms)':>12}")
    for aresta in rede["arestas"]:
        origem, destino, distancia, tipo, tempo = aresta
        perda_percentual = (1 - math.exp(-COEFICIENTE_PERDA[tipo] * distancia)) * 100
        print(f"  {origem:<8}{destino:<9}{tipo:<13}{formatar(distancia, 0):>9}"
              f"{formatar(perda_percentual, 1):>11}{formatar(tempo, 1):>12}")


def mostrar_mapa(rede):
    """ PROTÓTIPO: mostrar_mapa(rede: dict): None
    Desenha em texto a posição de cada módulo (norte para cima), usando as coordenadas x e y. """

    largura = 66
    altura = 21
    xs = []
    ys = []
    for codigo in rede["ordem"]:
        xs.append(rede["modulos"][codigo]["fixos"][POS_X])
        ys.append(rede["modulos"][codigo]["fixos"][POS_Y])
    menor_x = min(xs)
    maior_x = max(xs)
    menor_y = min(ys)
    maior_y = max(ys)
    grade = []
    for linha in range(altura):
        grade.append([" "] * largura)
    for codigo in rede["ordem"]:
        x = rede["modulos"][codigo]["fixos"][POS_X]
        y = rede["modulos"][codigo]["fixos"][POS_Y]
        coluna = int((x - menor_x) / (maior_x - menor_x) * (largura - 4))
        linha = int((maior_y - y) / (maior_y - menor_y) * (altura - 1))
        while grade[linha][coluna] != " " and linha < altura - 1:
            linha = linha + 1  # se o lugar estiver ocupado, desce uma linha
        for i in range(3):
            grade[linha][coluna + i] = codigo[i]
    print("MAPA DE POSIÇÕES (norte para cima; as ligações estão na tabela de conexões)")
    print("  +" + "-" * largura + "+")
    for linha in grade:
        print("  |" + "".join(linha) + "|")
    print("  +" + "-" * largura + "+")


def visualizar_rede(rede):
    """ PROTÓTIPO: visualizar_rede(rede: dict): None
    Mostra a rede da colônia de quatro formas: mapa, conexões, lista e matriz de adjacência. """

    titulo("REDE DA COLÔNIA AURORA SIGER")
    print(f"{len(rede['ordem'])} módulos (vértices) e {len(rede['arestas'])} conexões (arestas).")
    print()
    mostrar_mapa(rede)
    print()
    mostrar_conexoes(rede)
    print()
    mostrar_lista_adjacencia(rede)
    print()
    mostrar_matriz(rede, "distancia")


def buscar_modulo(rede, texto):
    """ PROTÓTIPO: buscar_modulo(rede: dict, texto: str): str | None
    Acha um módulo pelo número da lista (1, 2...) ou pelo código (ARM, med...). Devolve o código
    ou None se não existir. """

    texto = texto.strip().upper()
    if texto in rede["modulos"]:
        return texto
    if texto.isdigit() and 1 <= int(texto) <= len(rede["ordem"]):
        return rede["ordem"][int(texto) - 1]
    return None


def criticidade(rede, codigo):
    """ PROTÓTIPO: criticidade(rede: dict, codigo: str): float
    Índice de 0 a 100 que resume a importância do módulo para a colônia:
    50% prioridade operacional, 30% número de conexões, 20% necessidade de comunicação.
    Cada parte é primeiro dividida pelo maior valor da rede, para ficar entre 0 e 1. """

    maior_grau = 1
    maior_comunicacao = 1.0
    for outro in rede["ordem"]:
        if grau(rede, outro) > maior_grau:
            maior_grau = grau(rede, outro)
        if rede["modulos"][outro]["comunicacao"] > maior_comunicacao:
            maior_comunicacao = rede["modulos"][outro]["comunicacao"]
    modulo = rede["modulos"][codigo]
    indice = (PESO_PRIORIDADE * modulo["prioridade"] / 5
              + PESO_CONEXOES * grau(rede, codigo) / maior_grau
              + PESO_COMUNICACAO * modulo["comunicacao"] / maior_comunicacao)
    return indice * 100


def mostrar_modulo(rede, codigo):
    """ PROTÓTIPO: mostrar_modulo(rede: dict, codigo: str): None
    Mostra todas as informações de um módulo e as suas conexões. """

    modulo = rede["modulos"][codigo]
    nome, tipo, x, y = modulo["fixos"]
    titulo("MÓDULO " + codigo + " - " + nome)
    print(f"Tipo: {tipo} | posição: ({formatar(x, 0)} m, {formatar(y, 0)} m)")
    print(f"Situação operacional: {NOMES_STATUS[modulo['status']]}")
    print(f"Consumo de energia: {formatar(modulo['consumo'], 1)} kW")
    if modulo["geracao"] > 0:
        print(f"Geração de energia: {formatar(modulo['geracao'], 1)} kW")
    print(f"Prioridade operacional: {modulo['prioridade']} (de 1 a 5)")
    print(f"Capacidade de armazenamento: {formatar(modulo['capacidade'], 1)} kWh")
    print(f"Necessidade de comunicação: {formatar(modulo['comunicacao'], 0)} trocas por dia")
    print(f"Índice de criticidade: {formatar(criticidade(rede, codigo), 1)} de 100")
    print(f"Conexões ({grau(rede, codigo)}):")
    for vizinho in rede["ordem"]:
        if vizinho in rede["adjacencia"][codigo]:
            distancia, perda, tempo = rede["adjacencia"][codigo][vizinho]
            print(f"   {vizinho} - {nome_do(rede, vizinho):<26} {formatar(distancia, 0):>5} m | "
                  f"perda {formatar((1 - math.exp(-perda)) * 100, 1)}% | {formatar(tempo, 1)} ms")
