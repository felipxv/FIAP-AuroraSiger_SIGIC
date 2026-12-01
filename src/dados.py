""" Leitura dos arquivos CSV e montagem das estruturas de dados da rede do SIGIC.
 Cada estrutura existe por um motivo:
   dicionário de dicionários -> adjacencia e modulos: acesso direto pelo código do módulo;
   lista de listas (matriz)  -> montar_matriz: visualizar a rede e conferir a simetria;
   tupla                     -> fixos = (nome, tipo, x, y), arestas e pesos (distância, perda, tempo);
   lista                     -> ordem dos módulos, arestas e registro de decisões. """

import os
from constantes import COEFICIENTE_PERDA, POSICAO_CRITERIO, NOME, TIPO
from validacao import validar_linha_modulo, validar_linha_conexao

# Caminhos calculados a partir deste arquivo, para o programa rodar de qualquer pasta
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAMINHO_MODULOS = os.path.join(RAIZ, "arquivos_auxiliares", "modulos.csv")
CAMINHO_CONEXOES = os.path.join(RAIZ, "arquivos_auxiliares", "conexoes.csv")


def ler_linhas(caminho):
    """ PROTÓTIPO: ler_linhas(caminho: str): list[str]
    Lê um arquivo de texto e devolve uma lista com uma string por linha. """

    with open(caminho, encoding="utf-8") as arquivo:
        return arquivo.read().splitlines()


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


def modulos_fora_de_operacao(rede):
    """ PROTÓTIPO: modulos_fora_de_operacao(rede: dict): list[str]
    Lista os módulos em manutenção, que não podem repassar energia. """

    lista = []
    for codigo in rede["ordem"]:
        if rede["modulos"][codigo]["status"] == "manutencao":
            lista.append(codigo)
    return lista


def registrar_decisao(rede, acao, motivo):
    """ PROTÓTIPO: registrar_decisao(rede: dict, acao: str, motivo: str): None
    Guarda no registro de governança cada decisão automática do sistema, com o critério usado.
    Cada registro é uma tupla (número, ação, motivo). """

    rede["registro"].append((len(rede["registro"]) + 1, acao, motivo))


def achar_modulo_por_tipo(rede, tipo):
    """ PROTÓTIPO: achar_modulo_por_tipo(rede: dict, tipo: str): str | None
    Devolve o código do primeiro módulo de um tipo (por exemplo, o de geração). """

    for codigo in rede["ordem"]:
        if rede["modulos"][codigo]["fixos"][TIPO] == tipo:
            return codigo
    return None


def geracao_total(rede):
    """ PROTÓTIPO: geracao_total(rede: dict): float
    Soma a geração de energia dos módulos que estão em operação (kW). """

    total = 0.0
    for codigo in rede["ordem"]:
        if rede["modulos"][codigo]["status"] != "manutencao":
            total = total + rede["modulos"][codigo]["geracao"]
    return total


def consumo_total(rede):
    """ PROTÓTIPO: consumo_total(rede: dict): float
    Soma o consumo de todos os módulos em operação (kW). """

    total = 0.0
    for codigo in rede["ordem"]:
        if rede["modulos"][codigo]["status"] != "manutencao":
            total = total + rede["modulos"][codigo]["consumo"]
    return total
