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
