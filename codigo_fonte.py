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


# ======================================================================================
# SEÇÃO 3: exploração da rede com BFS e DFS, e conexões críticas
# ======================================================================================

def conexao_removida(a, b, removidas):
    """ PROTÓTIPO: conexao_removida(a: str, b: str, removidas: list[tuple]): bool
    Diz se a conexão entre a e b está na lista de conexões desligadas (em qualquer ordem). """

    return (a, b) in removidas or (b, a) in removidas


def vizinhos_validos(rede, codigo, bloqueados, removidas):
    """ PROTÓTIPO: vizinhos_validos(rede: dict, codigo: str, bloqueados: list[str], removidas: list[tuple]): list[str]
    Vizinhos que podem ser usados agora: módulos que não estão bloqueados (fora de operação) e
    ligados por conexões que não foram removidas. A ordem segue a do arquivo, para o resultado
    ser sempre o mesmo. """

    lista = []
    for vizinho in rede["ordem"]:
        if vizinho in rede["adjacencia"][codigo]:
            if vizinho not in bloqueados and not conexao_removida(codigo, vizinho, removidas):
                lista.append(vizinho)
    return lista


def bfs(rede, origem, bloqueados, removidas):
    """ PROTÓTIPO: bfs(rede: dict, origem: str, bloqueados: list[str], removidas: list[tuple]): tuple[list, dict, dict]
    BUSCA EM LARGURA: visita primeiro os vizinhos, depois os vizinhos dos vizinhos, e assim por diante.
    Usa uma FILA. Devolve (ordem de visita, nível de cada módulo, pai de cada módulo).
    O nível é o número mínimo de saltos desde a origem. """

    nivel = {origem: 0}
    pai = {origem: None}
    ordem = [origem]
    fila = [origem]
    while len(fila) > 0:
        atual = fila.pop(0)  # sai o que entrou primeiro
        for vizinho in vizinhos_validos(rede, atual, bloqueados, removidas):
            if vizinho not in nivel:
                nivel[vizinho] = nivel[atual] + 1
                pai[vizinho] = atual
                ordem.append(vizinho)
                fila.append(vizinho)
    return ordem, nivel, pai


def dfs(rede, origem, bloqueados, removidas):
    """ PROTÓTIPO: dfs(rede: dict, origem: str, bloqueados: list[str], removidas: list[tuple]): tuple[list, dict]
    BUSCA EM PROFUNDIDADE: segue por um caminho até o fim antes de voltar e tentar outro.
    Usa uma PILHA de tuplas (módulo, de onde veio). Devolve (ordem de visita, pai de cada módulo). """

    visitados = []
    pai = {}
    pilha = [(origem, None)]
    while len(pilha) > 0:
        atual, anterior = pilha.pop()  # sai o que entrou por último
        if atual in visitados:
            continue
        visitados.append(atual)
        pai[atual] = anterior
        vizinhos = vizinhos_validos(rede, atual, bloqueados, removidas)
        # empilha de trás para frente, para o primeiro vizinho ser o primeiro a ser visitado
        for i in range(len(vizinhos) - 1, -1, -1):
            if vizinhos[i] not in visitados:
                pilha.append((vizinhos[i], atual))
    return visitados, pai


def mostrar_arvore(raiz, ordem, pai, profundidade):
    """ PROTÓTIPO: mostrar_arvore(raiz: str, ordem: list[str], pai: dict, profundidade: dict): None
    Imprime a árvore de exploração na ordem em que os módulos foram visitados, com recuo
    proporcional à profundidade e indicando de qual módulo cada um foi descoberto. """

    for codigo in ordem:
        if codigo == raiz:
            descoberto = "origem"
        else:
            descoberto = "descoberto a partir de " + pai[codigo]
        print("   " + "    " * profundidade[codigo] + codigo + " (" + descoberto + ")")


def calcular_profundidades(pai, raiz):
    """ PROTÓTIPO: calcular_profundidades(pai: dict, raiz: str): dict
    Calcula a profundidade de cada módulo na árvore descrita pelo dicionário de pais. """

    profundidade = {}
    for codigo in pai:
        passos = 0
        atual = codigo
        while atual != raiz:
            atual = pai[atual]
            passos = passos + 1
        profundidade[codigo] = passos
    return profundidade


def modulos_fora_de_operacao(rede):
    """ PROTÓTIPO: modulos_fora_de_operacao(rede: dict): list[str]
    Lista os módulos em manutenção, que não podem repassar energia. """

    lista = []
    for codigo in rede["ordem"]:
        if rede["modulos"][codigo]["status"] == "manutencao":
            lista.append(codigo)
    return lista


def conexoes_criticas(rede):
    """ PROTÓTIPO: conexoes_criticas(rede: dict): list[tuple]
    Acha as PONTES da rede: conexões que, se forem rompidas, deixam parte da colônia sem caminho
    até o resto. Para cada conexão, ela é retirada e a BFS testa se os dois lados ainda se
    alcançam. Devolve tuplas (conexão, módulos que ficariam isolados do lado menor). """

    criticas = []
    for aresta in rede["arestas"]:
        origem = aresta[0]
        destino = aresta[1]
        alcancados = bfs(rede, origem, [], [(origem, destino)])[0]
        if destino not in alcancados:
            lado_origem = alcancados
            lado_destino = []
            for codigo in rede["ordem"]:
                if codigo not in alcancados:
                    lado_destino.append(codigo)
            if len(lado_destino) < len(lado_origem):
                criticas.append((aresta, lado_destino))
            else:
                criticas.append((aresta, lado_origem))
    return criticas


def modulos_criticos(rede):
    """ PROTÓTIPO: modulos_criticos(rede: dict): list[tuple]
    Acha os módulos cuja falta separa a rede (pontos de articulação). Cada módulo é retirado e a
    BFS testa quem ainda é alcançável. Devolve tuplas (módulo, módulos que ficariam isolados). """

    criticos = []
    for codigo in rede["ordem"]:
        inicio = None
        for outro in rede["ordem"]:
            if outro != codigo:
                inicio = outro
                break
        alcancados = bfs(rede, inicio, [codigo], [])[0]
        isolados = []
        for outro in rede["ordem"]:
            if outro != codigo and outro not in alcancados:
                isolados.append(outro)
        if len(isolados) > 0:
            criticos.append((codigo, isolados))
    return criticos


def explorar_rede(rede, origem, bloqueados):
    """ PROTÓTIPO: explorar_rede(rede: dict, origem: str, bloqueados: list[str]): None
    Roda BFS e DFS a partir de um módulo e compara as duas explorações. """

    titulo("EXPLORAÇÃO DA REDE A PARTIR DE " + origem + " - " + nome_do(rede, origem))
    ordem_bfs, nivel, pai_bfs = bfs(rede, origem, bloqueados, [])
    print("BFS (busca em largura, usa fila): visita por distância em saltos.")
    print("   ordem de visita: " + " -> ".join(ordem_bfs))
    mostrar_arvore(origem, ordem_bfs, pai_bfs, nivel)
    saltos_maximos = 0
    for codigo in nivel:
        if nivel[codigo] > saltos_maximos:
            saltos_maximos = nivel[codigo]
    print(f"   alcança {len(ordem_bfs)} de {len(rede['ordem'])} módulos, a até {saltos_maximos} salto(s).")
    print()
    ordem_dfs, pai_dfs = dfs(rede, origem, bloqueados, [])
    profundidade = calcular_profundidades(pai_dfs, origem)
    print("DFS (busca em profundidade, usa pilha): segue um caminho até o fim antes de voltar.")
    print("   ordem de visita: " + " -> ".join(ordem_dfs))
    mostrar_arvore(origem, ordem_dfs, pai_dfs, profundidade)
    print()
    isolados = []
    for codigo in rede["ordem"]:
        if codigo not in ordem_bfs and codigo not in bloqueados:
            isolados.append(codigo)
    if len(isolados) == 0:
        print("A rede está conectada: todos os módulos em operação são alcançáveis.")
    else:
        print("Módulos que NÃO são alcançáveis: " + ", ".join(isolados))


def mostrar_criticas(rede):
    """ PROTÓTIPO: mostrar_criticas(rede: dict): None
    Mostra as conexões e os módulos que não podem falhar sem separar a rede. """

    titulo("CONEXÕES E MÓDULOS CRÍTICOS")
    criticas = conexoes_criticas(rede)
    print("Conexões críticas (se romperem, parte da colônia fica isolada):")
    if len(criticas) == 0:
        print("   nenhuma: toda conexão tem um caminho alternativo.")
    for aresta, isolados in criticas:
        print(f"   {aresta[0]} - {aresta[1]}  ({formatar(aresta[2], 0)} m): isolaria {', '.join(isolados)}")
    print()
    print("Módulos críticos (se pararem, parte da colônia fica isolada):")
    criticos = modulos_criticos(rede)
    if len(criticos) == 0:
        print("   nenhum.")
    for codigo, isolados in criticos:
        print(f"   {codigo} - {nome_do(rede, codigo)}: isolaria {', '.join(isolados)}")
    print()
    print("Quanto mais conexões críticas, menos redundância: um único defeito derruba o serviço.")


# ======================================================================================
# SEÇÃO 4: caminhos mínimos com o algoritmo de Dijkstra
# ======================================================================================

def dijkstra(rede, origem, criterio, bloqueados, removidas):
    """ PROTÓTIPO: dijkstra(rede: dict, origem: str, criterio: str, bloqueados: list[str], removidas: list[tuple]): tuple[dict, dict]
    ALGORITMO DE DIJKSTRA: acha o menor custo da origem até todos os módulos. A cada passo, fecha o
    módulo aberto de menor custo e confere se passar por ele melhora o custo dos vizinhos.
    Devolve (custo de cada módulo, módulo anterior no melhor caminho). O custo pode ser a distância,
    a perda de energia ou o tempo de transmissão, conforme o critério. """

    posicao = POSICAO_CRITERIO[criterio]
    custo = {}
    anterior = {}
    fechados = []
    for codigo in rede["ordem"]:
        custo[codigo] = INFINITO
        anterior[codigo] = None
    custo[origem] = 0.0
    while True:
        atual = None
        menor = INFINITO
        for codigo in rede["ordem"]:
            if codigo not in fechados and codigo not in bloqueados and custo[codigo] < menor:
                menor = custo[codigo]
                atual = codigo
        if atual is None:
            break
        fechados.append(atual)
        for vizinho in vizinhos_validos(rede, atual, bloqueados, removidas):
            novo_custo = custo[atual] + rede["adjacencia"][atual][vizinho][posicao]
            if novo_custo < custo[vizinho]:
                custo[vizinho] = novo_custo
                anterior[vizinho] = atual
    return custo, anterior


def reconstruir_caminho(anterior, origem, destino):
    """ PROTÓTIPO: reconstruir_caminho(anterior: dict, origem: str, destino: str): list[str]
    Volta do destino até a origem pelos 'anteriores' e devolve o caminho na ordem certa.
    Devolve lista vazia se o destino não foi alcançado. """

    caminho = [destino]
    atual = destino
    while atual != origem:
        if atual not in anterior or anterior[atual] is None:
            return []
        atual = anterior[atual]
        caminho.insert(0, atual)
    return caminho


def caminho_minimo(rede, origem, destino, criterio, bloqueados, removidas):
    """ PROTÓTIPO: caminho_minimo(rede: dict, origem: str, destino: str, criterio: str, bloqueados: list[str], removidas: list[tuple]): tuple[float | None, list[str]]
    Roda o Dijkstra e devolve (custo, caminho). Se não houver caminho, devolve (None, []). """

    if origem in bloqueados or destino in bloqueados:
        return None, []
    custo, anterior = dijkstra(rede, origem, criterio, bloqueados, removidas)
    if custo[destino] >= INFINITO:
        return None, []
    return custo[destino], reconstruir_caminho(anterior, origem, destino)


def somar_pesos(rede, caminho, criterio):
    """ PROTÓTIPO: somar_pesos(rede: dict, caminho: list[str], criterio: str): float
    Soma o peso (distância, perda ou tempo) de todas as conexões do caminho. """

    posicao = POSICAO_CRITERIO[criterio]
    total = 0.0
    for i in range(len(caminho) - 1):
        total = total + rede["adjacencia"][caminho[i]][caminho[i + 1]][posicao]
    return total


def eficiencia_da_rota(rede, caminho):
    """ PROTÓTIPO: eficiencia_da_rota(rede: dict, caminho: list[str]): float
    Fração da energia que chega ao fim do caminho. Cada cabo deixa passar e^(-k.d) da energia, e
    o produto dessas frações é e^(-soma das perdas), por isso a soma das perdas basta. """

    return math.exp(-somar_pesos(rede, caminho, "perda"))


def formatar_caminho(caminho):
    """ PROTÓTIPO: formatar_caminho(caminho: list[str]): str
    Escreve o caminho com setas, como ARM -> CTR -> MED. """

    return " -> ".join(caminho)


def mostrar_caminho(rede, origem, destino, criterio, bloqueados, removidas):
    """ PROTÓTIPO: mostrar_caminho(rede: dict, origem: str, destino: str, criterio: str, bloqueados: list[str], removidas: list[tuple]): None
    Mostra o melhor caminho segundo um critério e os três totais dele (distância, perda e tempo). """

    custo, caminho = caminho_minimo(rede, origem, destino, criterio, bloqueados, removidas)
    print(f"Critério: {NOMES_CRITERIO[criterio]}")
    if custo is None:
        print("   SEM CAMINHO: não há rota disponível entre os dois módulos.")
        return
    perda_total = (1 - eficiencia_da_rota(rede, caminho)) * 100
    print("   caminho: " + formatar_caminho(caminho))
    print(f"   {len(caminho) - 1} salto(s) | {formatar(somar_pesos(rede, caminho, 'distancia'), 0)} m | "
          f"perda de {formatar(perda_total, 2)}% | {formatar(somar_pesos(rede, caminho, 'tempo'), 1)} ms")


def mostrar_todos_os_criterios(rede, origem, destino, bloqueados):
    """ PROTÓTIPO: mostrar_todos_os_criterios(rede: dict, origem: str, destino: str, bloqueados: list[str]): None
    Roda o Dijkstra com os três critérios e mostra que o caminho mais curto nem sempre é o que
    desperdiça menos energia. """

    titulo("CAMINHO MÍNIMO (DIJKSTRA): " + nome_do(rede, origem) + " -> " + nome_do(rede, destino))
    caminhos = []
    for criterio in CRITERIOS:
        mostrar_caminho(rede, origem, destino, criterio, bloqueados, [])
        custo, caminho = caminho_minimo(rede, origem, destino, criterio, bloqueados, [])
        caminhos.append(caminho)
    print()
    if caminhos[0] != caminhos[1]:
        print("Atenção: o caminho mais curto NÃO é o que menos perde energia. Para alimentar o módulo")
        print("com o menor desperdício, a melhor rota é a de menor perda.")
    else:
        print("Neste caso, o caminho mais curto também é o de menor perda de energia.")
