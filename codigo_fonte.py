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


# ======================================================================================
# SEÇÃO 5: otimização de rotas, simulações de falha, escassez e expansão
# ======================================================================================

def registrar_decisao(rede, acao, motivo):
    """ PROTÓTIPO: registrar_decisao(rede: dict, acao: str, motivo: str): None
    Guarda no registro de governança cada decisão automática do sistema, com o critério usado.
    Cada registro é uma tupla (número, ação, motivo). """

    rede["registro"].append((len(rede["registro"]) + 1, acao, motivo))


def plano_de_rotas(rede, origem, criterio, bloqueados, removidas):
    """ PROTÓTIPO: plano_de_rotas(rede: dict, origem: str, criterio: str, bloqueados: list[str], removidas: list[tuple]): list[tuple]
    Calcula a melhor rota da origem até cada outro módulo. Devolve tuplas
    (destino, caminho, distância em m, perda em %, tempo em ms). O caminho é [] se o módulo
    estiver isolado ou fora de operação. """

    plano = []
    if origem in bloqueados:
        custo = {}
        anterior = {}
    else:
        custo, anterior = dijkstra(rede, origem, criterio, bloqueados, removidas)
    for destino in rede["ordem"]:
        if destino == origem:
            continue
        caminho = []
        if destino in anterior and destino not in bloqueados and custo[destino] < INFINITO:
            caminho = reconstruir_caminho(anterior, origem, destino)
        if len(caminho) == 0:
            plano.append((destino, [], 0.0, 0.0, 0.0))
        else:
            perda = (1 - eficiencia_da_rota(rede, caminho)) * 100
            plano.append((destino, caminho, somar_pesos(rede, caminho, "distancia"), perda,
                          somar_pesos(rede, caminho, "tempo")))
    return plano


def comparar_rotas(rede, origem, bloqueados):
    """ PROTÓTIPO: comparar_rotas(rede: dict, origem: str, bloqueados: list[str]): tuple[list[tuple], float]
    OTIMIZAÇÃO DE ROTAS: compara a rota com menos saltos (BFS) com a rota de menor perda (Dijkstra).
    Para entregar o consumo de um módulo, a origem precisa enviar consumo / eficiência da rota, então
    uma rota melhor poupa energia na origem. Devolve as linhas
    (destino, rota BFS, rota ótima, perda BFS %, perda ótima %, economia em kW) e a economia total. """

    pai = bfs(rede, origem, bloqueados, [])[2]
    custo, anterior = dijkstra(rede, origem, "perda", bloqueados, [])
    linhas = []
    economia_total = 0.0
    for destino in rede["ordem"]:
        if destino == origem or destino in bloqueados:
            continue
        rota_bfs = reconstruir_caminho(pai, origem, destino)
        rota_otima = reconstruir_caminho(anterior, origem, destino)
        if len(rota_bfs) == 0 or len(rota_otima) == 0:
            continue
        eficiencia_bfs = eficiencia_da_rota(rede, rota_bfs)
        eficiencia_otima = eficiencia_da_rota(rede, rota_otima)
        consumo = rede["modulos"][destino]["consumo"]
        economia = consumo / eficiencia_bfs - consumo / eficiencia_otima
        linhas.append((destino, rota_bfs, rota_otima, (1 - eficiencia_bfs) * 100,
                       (1 - eficiencia_otima) * 100, economia))
        economia_total = economia_total + economia
    return linhas, economia_total


def mostrar_otimizacao(rede, origem, bloqueados):
    """ PROTÓTIPO: mostrar_otimizacao(rede: dict, origem: str, bloqueados: list[str]): None
    Mostra o plano de rotas ótimo (menor perda) e quanto ele economiza em relação à rota de menos saltos. """

    titulo("OTIMIZAÇÃO DE ROTAS A PARTIR DE " + origem + " - " + nome_do(rede, origem))
    plano = plano_de_rotas(rede, origem, "perda", bloqueados, [])
    print("Melhor rota (menor perda) até cada módulo:")
    print(f"  {'DESTINO':<9}{'ROTA':<24}{'DIST (m)':>9}{'PERDA (%)':>11}{'TEMPO (ms)':>12}")
    for destino, caminho, distancia, perda, tempo in plano:
        if len(caminho) == 0:
            print(f"  {destino:<9}{'sem rota disponível':<24}")
        else:
            print(f"  {destino:<9}{formatar_caminho(caminho):<24}{formatar(distancia, 0):>9}"
                  f"{formatar(perda, 1):>11}{formatar(tempo, 1):>12}")
    print()
    linhas, economia_total = comparar_rotas(rede, origem, bloqueados)
    print("Comparação com a rota de menos saltos (BFS):")
    diferentes = 0
    for destino, rota_bfs, rota_otima, perda_bfs, perda_otima, economia in linhas:
        if rota_bfs != rota_otima:
            diferentes = diferentes + 1
            print(f"  {destino}: BFS {formatar_caminho(rota_bfs)} perde {formatar(perda_bfs, 2)}% | "
                  f"ótima {formatar_caminho(rota_otima)} perde {formatar(perda_otima, 2)}% | "
                  f"economia de {formatar(economia, 2)} kW")
    if diferentes == 0:
        print("  As duas estratégias escolhem as mesmas rotas.")
    print(f"Economia total na origem: {formatar(economia_total, 2)} kW de energia que deixa de ser perdida.")
    registrar_decisao(rede, "Plano de rotas a partir de " + origem,
                      "menor perda de energia; economia de " + formatar(economia_total, 2) + " kW sobre a rota de menos saltos")


def simular_falha(rede, origem, bloqueados_extra, removidas_extra):
    """ PROTÓTIPO: simular_falha(rede: dict, origem: str, bloqueados_extra: list[str], removidas_extra: list[tuple]): list[tuple]
    Compara o plano de rotas (menor perda) antes e depois de uma falha. Devolve tuplas
    (destino, situação, rota depois, perda antes %, perda depois %). A situação é SEM ALTERAÇÃO,
    DESVIO, ISOLADO ou FORA DE OPERAÇÃO. """

    base = modulos_fora_de_operacao(rede)
    antes = plano_de_rotas(rede, origem, "perda", base, [])
    depois = plano_de_rotas(rede, origem, "perda", base + bloqueados_extra, removidas_extra)
    resultado = []
    for i in range(len(antes)):
        destino = antes[i][0]
        if destino in bloqueados_extra:
            situacao = "FORA DE OPERAÇÃO"
        elif len(depois[i][1]) == 0:
            situacao = "ISOLADO"
        elif depois[i][1] == antes[i][1]:
            situacao = "SEM ALTERAÇÃO"
        else:
            situacao = "DESVIO"
        resultado.append((destino, situacao, depois[i][1], antes[i][3], depois[i][3]))
    return resultado


def mostrar_falha(rede, origem, bloqueados_extra, removidas_extra, descricao):
    """ PROTÓTIPO: mostrar_falha(rede: dict, origem: str, bloqueados_extra: list[str], removidas_extra: list[tuple], descricao: str): None
    Mostra o efeito de uma falha na distribuição de energia a partir da origem. """

    titulo("SIMULAÇÃO DE FALHA: " + descricao)
    print("Distribuição de energia a partir de " + origem + " - " + nome_do(rede, origem))
    resultado = simular_falha(rede, origem, bloqueados_extra, removidas_extra)
    print(f"  {'DESTINO':<9}{'SITUAÇÃO':<19}{'PERDA ANTES':>12}{'PERDA DEPOIS':>14}   NOVA ROTA")
    isolados = []
    for destino, situacao, rota, perda_antes, perda_depois in resultado:
        if situacao == "ISOLADO":
            isolados.append(destino)
            print(f"  {destino:<9}{situacao:<19}{formatar(perda_antes, 1) + '%':>12}{'-':>14}   sem rota")
        elif situacao == "FORA DE OPERAÇÃO":
            print(f"  {destino:<9}{situacao:<19}{formatar(perda_antes, 1) + '%':>12}{'-':>14}   -")
        else:
            print(f"  {destino:<9}{situacao:<19}{formatar(perda_antes, 1) + '%':>12}"
                  f"{formatar(perda_depois, 1) + '%':>14}   {formatar_caminho(rota)}")
    print()
    if len(isolados) > 0:
        verbo = "ficaria"
        if len(isolados) > 1:
            verbo = "ficariam"
        print("ALERTA: " + ", ".join(isolados) + " " + verbo + " sem energia. É uma falha crítica.")
        decisao = "falha crítica, " + str(len(isolados)) + " módulo(s) isolado(s)"
    else:
        print("Nenhum módulo em operação ficou isolado: a rede tem caminho alternativo.")
        decisao = "falha absorvida pela rede"
    registrar_decisao(rede, "Simulação de falha: " + descricao, decisao)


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


def distribuir_energia(rede, fator_geracao):
    """ PROTÓTIPO: distribuir_energia(rede: dict, fator_geracao: float): tuple[list[tuple], float, float]
    SIMULAÇÃO DE ESCASSEZ: a geração disponível é a geração total vezes o fator (por exemplo 0,6 em uma
    tempestade de poeira). Os módulos são atendidos por prioridade (maior primeiro; no empate, o de
    menor consumo). Cada módulo exige consumo / eficiência da rota de menor perda, pois parte da
    energia se perde no caminho. Devolve (linhas, energia que sobrou, energia que faltou), sendo cada
    linha (código, prioridade, consumo, % atendido, energia necessária na origem). """

    fonte = achar_modulo_por_tipo(rede, "geracao")
    bloqueados = modulos_fora_de_operacao(rede)
    disponivel = geracao_total(rede) * fator_geracao
    fila_de_atendimento = []
    for codigo in rede["ordem"]:
        if codigo not in bloqueados:
            fila_de_atendimento.append((codigo, rede["modulos"][codigo]["prioridade"],
                                        rede["modulos"][codigo]["consumo"]))
    fila_de_atendimento = ordenar(fila_de_atendimento, 2, False)   # menor consumo primeiro
    fila_de_atendimento = ordenar(fila_de_atendimento, 1, True)    # depois, maior prioridade primeiro
    linhas = []
    faltou = 0.0
    for codigo, prioridade, consumo in fila_de_atendimento:
        if codigo == fonte:
            eficiencia = 1.0
        else:
            custo, caminho = caminho_minimo(rede, fonte, codigo, "perda", bloqueados, [])
            if custo is None:
                linhas.append((codigo, prioridade, consumo, 0.0, 0.0))
                faltou = faltou + consumo
                continue
            eficiencia = math.exp(-custo)
        necessario = consumo / eficiencia
        if disponivel >= necessario:
            atendido = 100.0
            disponivel = disponivel - necessario
        else:
            atendido = disponivel / necessario * 100
            faltou = faltou + (necessario - disponivel)
            disponivel = 0.0
        linhas.append((codigo, prioridade, consumo, atendido, necessario))
    return linhas, disponivel, faltou


def mostrar_escassez(rede, fator_geracao):
    """ PROTÓTIPO: mostrar_escassez(rede: dict, fator_geracao: float): None
    Mostra quem recebe energia quando a geração cai, e por quanto tempo o armazenamento cobre o déficit. """

    titulo("SIMULAÇÃO DE ESCASSEZ: GERAÇÃO EM " + formatar(fator_geracao * 100, 0) + "% DA CAPACIDADE")
    linhas, sobra, faltou = distribuir_energia(rede, fator_geracao)
    print(f"Geração disponível: {formatar(geracao_total(rede) * fator_geracao, 1)} kW "
          f"(capacidade total de {formatar(geracao_total(rede), 1)} kW)")
    print(f"  {'MÓDULO':<8}{'PRIOR.':>7}{'CONSUMO':>10}{'ATENDIDO':>10}   SITUAÇÃO")
    desligados = []
    for codigo, prioridade, consumo, atendido, necessario in linhas:
        if atendido >= 99.99:
            situacao = "normal"
        elif atendido > 0:
            situacao = "RACIONADO"
        else:
            situacao = "SEM ENERGIA"
            desligados.append(codigo)
        print(f"  {codigo:<8}{prioridade:>7}{formatar(consumo, 1):>8} kW{formatar(atendido, 0):>9}%   {situacao}")
    print()
    if faltou <= 0.0001:
        print("Toda a demanda é atendida. Sobram " + formatar(sobra, 1) + " kW.")
        decisao = "demanda totalmente atendida"
    else:
        deposito = achar_modulo_por_tipo(rede, "armazenamento")
        print(f"Faltam {formatar(faltou, 1)} kW para atender toda a demanda (consumo dos módulos mais as perdas nos cabos).")
        if deposito is not None:
            horas = rede["modulos"][deposito]["capacidade"] / faltou
            print(f"O armazenamento ({formatar(rede['modulos'][deposito]['capacidade'], 0)} kWh) cobre esse déficit "
                  f"por cerca de {formatar(horas, 1)} horas.")
        if len(desligados) > 0:
            print("Módulos sem energia: " + ", ".join(desligados) + " (os de menor prioridade).")
        decisao = "racionamento por prioridade; faltam " + formatar(faltou, 1) + " kW"
    registrar_decisao(rede, "Escassez com geração a " + formatar(fator_geracao * 100, 0) + "%", decisao)


def estimar_distancia(rede, a, b):
    """ PROTÓTIPO: estimar_distancia(rede: dict, a: str, b: str): float
    Estima o comprimento de um cabo novo entre dois módulos: a distância em linha reta (pelas
    coordenadas) mais 10% para contornar o terreno, arredondada de 5 em 5 metros. """

    xa = rede["modulos"][a]["fixos"][POS_X]
    ya = rede["modulos"][a]["fixos"][POS_Y]
    xb = rede["modulos"][b]["fixos"][POS_X]
    yb = rede["modulos"][b]["fixos"][POS_Y]
    reta = math.sqrt((xa - xb) ** 2 + (ya - yb) ** 2)
    return round(reta * 1.1 / 5) * 5.0


def propor_conexoes(rede):
    """ PROTÓTIPO: propor_conexoes(rede: dict): list[tuple]
    EXPANSÃO ORGANIZADA: para cada conexão crítica, propõe o cabo novo mais curto que liga os dois
    lados da rede e cria um caminho alternativo. Devolve tuplas (módulo A, módulo B, distância). """

    propostas = []
    for aresta, lado_menor in conexoes_criticas(rede):
        melhor = None
        for a in lado_menor:
            for b in rede["ordem"]:
                if b not in lado_menor and b not in rede["adjacencia"][a]:
                    distancia = estimar_distancia(rede, a, b)
                    if melhor is None or distancia < melhor[2]:
                        melhor = (a, b, distancia)
        if melhor is not None:
            propostas.append(melhor)
    return propostas


def adicionar_conexao(rede, a, b, distancia):
    """ PROTÓTIPO: adicionar_conexao(rede: dict, a: str, b: str, distancia: float): None
    Cria um cabo secundário novo entre os módulos (só na memória) e refaz a lista de adjacência. """

    tempo = round(2.0 + distancia / 100, 1)
    rede["arestas"].append((a, b, distancia, "secundario", tempo))
    rede["adjacencia"] = montar_adjacencia(rede["ordem"], rede["arestas"])
    registrar_decisao(rede, "Nova conexão " + a + " - " + b + " (" + formatar(distancia, 0) + " m)",
                      "criada para dar caminho alternativo a uma conexão crítica")


# ======================================================================================
# SEÇÃO 6: modelagem matemática (perda, crescimento do consumo e comportamento do armazenamento)
# ======================================================================================

def perda_percentual(distancia, coeficiente):
    """ PROTÓTIPO: perda_percentual(distancia: float, coeficiente: float): float
    MODELO 1 (perda na transmissão): L(d) = 100 . (1 - e^(-k.d)), em %.
    d é a distância do cabo em metros e k é o coeficiente de perda do cabo (por metro). """

    return 100 * (1 - math.exp(-coeficiente * distancia))


def taxa_de_perda(distancia, coeficiente):
    """ PROTÓTIPO: taxa_de_perda(distancia: float, coeficiente: float): float
    Derivada do modelo 1: L'(d) = 100 . k . e^(-k.d), em pontos percentuais por metro.
    Diz quanto a perda aumenta ao acrescentar mais um metro de cabo. """

    return 100 * coeficiente * math.exp(-coeficiente * distancia)


def perda_cabo_principal(distancia):
    """ PROTÓTIPO: perda_cabo_principal(distancia: float): float
    Perda (%) de um cabo principal com a distância dada. """

    return perda_percentual(distancia, COEFICIENTE_PERDA["principal"])


def perda_cabo_secundario(distancia):
    """ PROTÓTIPO: perda_cabo_secundario(distancia: float): float
    Perda (%) de um cabo secundário com a distância dada. """

    return perda_percentual(distancia, COEFICIENTE_PERDA["secundario"])


def derivada_numerica(funcao, x, h):
    """ PROTÓTIPO: derivada_numerica(funcao: function, x: float, h: float): float
    Derivada aproximada pela definição: (f(x + h) - f(x)) / h, com h pequeno. Serve para conferir
    a derivada calculada à mão. """

    return (funcao(x + h) - funcao(x)) / h


def distancia_limite(perda_maxima_pct, coeficiente):
    """ PROTÓTIPO: distancia_limite(perda_maxima_pct: float, coeficiente: float): float
    Distância máxima de um cabo para não passar de uma perda dada: resolve L(d) = perda máxima,
    o que dá d = -ln(1 - perda máxima / 100) / k. """

    return -math.log(1 - perda_maxima_pct / 100) / coeficiente


def consumo_modelo(modulos):
    """ PROTÓTIPO: consumo_modelo(modulos: float): float
    MODELO 2 (crescimento do consumo): C(m) = C0 + a.m + b.m^2, em kW, para m módulos.
    C0 é o consumo fixo da infraestrutura, a é o consumo de cada módulo e b representa o custo
    extra de coordenar uma colônia maior (controle e comunicação). """

    return CONSUMO_BASE_KW + CONSUMO_POR_MODULO_KW * modulos + CONSUMO_ESCALA_KW * modulos * modulos


def consumo_marginal(modulos):
    """ PROTÓTIPO: consumo_marginal(modulos: float): float
    Derivada do modelo 2: C'(m) = a + 2.b.m. É o consumo que o próximo módulo acrescenta. """

    return CONSUMO_POR_MODULO_KW + 2 * CONSUMO_ESCALA_KW * modulos


def consumo_medio(modulos):
    """ PROTÓTIPO: consumo_medio(modulos: float): float
    Consumo médio por módulo: c(m) = C(m) / m = C0/m + a + b.m. """

    return consumo_modelo(modulos) / modulos


def tamanho_otimo():
    """ PROTÓTIPO: tamanho_otimo(): tuple[float, int]
    OTIMIZAÇÃO: acha o número de módulos que minimiza o consumo médio por módulo.
    Pela derivada: c'(m) = -C0/m^2 + b = 0, logo m* = raiz(C0 / b). Devolve (m* analítico, m* achado
    por busca de 1 a 40 módulos), para conferir um com o outro. """

    analitico = math.sqrt(CONSUMO_BASE_KW / CONSUMO_ESCALA_KW)
    melhor = 1
    for m in range(2, 41):
        if consumo_medio(m) < consumo_medio(melhor):
            melhor = m
    return analitico, melhor


def evoluir_armazenamento(capacidade, nivel_inicial, saldo_kw, horas):
    """ PROTÓTIPO: evoluir_armazenamento(capacidade: float, nivel_inicial: float, saldo_kw: float, horas: int): list[float]
    MODELO 3 (comportamento ao longo do tempo): b(t) = b0 + (G - C).t, limitado entre 0 e a capacidade.
    G - C é o saldo de energia (geração menos consumo) e é a derivada de b(t). Devolve o nível do
    armazenamento (kWh) em cada hora, de 0 até 'horas'. """

    niveis = [nivel_inicial]
    for hora in range(horas):
        proximo = niveis[hora] + saldo_kw
        if proximo > capacidade:
            proximo = capacidade
        if proximo < 0:
            proximo = 0.0
        niveis.append(proximo)
    return niveis


def mostrar_modelagem(rede):
    """ PROTÓTIPO: mostrar_modelagem(rede: dict): None
    Apresenta os três modelos: fórmula, variáveis, resultados com os dados da colônia e interpretação. """

    titulo("MODELAGEM MATEMÁTICA")

    print("MODELO 1 - PERDA DE ENERGIA NA TRANSMISSÃO")
    print("   Fórmula: L(d) = 100 . (1 - e^(-k.d))   [%]     Derivada: L'(d) = 100 . k . e^(-k.d)   [% por metro]")
    print("   Variáveis: d = distância do cabo (m); k = coeficiente do cabo (principal "
          + str(COEFICIENTE_PERDA["principal"]).replace(".", ",") + ", secundário "
          + str(COEFICIENTE_PERDA["secundario"]).replace(".", ",") + " por metro).")
    print(f"   {'DIST (m)':>9}{'PRINCIPAL':>12}{'SECUNDÁRIO':>13}{'TAXA PRINC.':>14}{'TAXA SEC.':>12}")
    for distancia in [100, 200, 300, 400, 500]:
        print(f"   {distancia:>9}{formatar(perda_cabo_principal(distancia), 2) + '%':>12}"
              f"{formatar(perda_cabo_secundario(distancia), 2) + '%':>13}"
              f"{formatar(taxa_de_perda(distancia, COEFICIENTE_PERDA['principal']), 4):>14}"
              f"{formatar(taxa_de_perda(distancia, COEFICIENTE_PERDA['secundario']), 4):>12}")
    exata = taxa_de_perda(300, COEFICIENTE_PERDA["secundario"])
    aproximada = derivada_numerica(perda_cabo_secundario, 300, 0.001)
    print(f"   Conferência em d = 300 m (secundário): derivada calculada {formatar(exata, 5)} | "
          f"pela definição {formatar(aproximada, 5)}")
    print("   Análise: a perda sempre cresce com a distância (L' > 0), mas cada metro extra perde um pouco")
    print("   menos que o anterior (L' diminui). Um cabo secundário perde quase o dobro de um principal.")
    print(f"   Limite de projeto (perda máxima de 10%): principal até {formatar(distancia_limite(10, COEFICIENTE_PERDA['principal']), 0)} m,"
          f" secundário até {formatar(distancia_limite(10, COEFICIENTE_PERDA['secundario']), 0)} m.")
    print("   Na colônia: cabos longos devem ser principais, e a rota escolhida deve somar o menor k.d.")
    print()

    print("MODELO 2 - CRESCIMENTO DO CONSUMO E TAMANHO IDEAL DA COLÔNIA")
    print("   Fórmula: C(m) = C0 + a.m + b.m^2  [kW]     Derivada: C'(m) = a + 2.b.m     Média: c(m) = C(m) / m")
    print(f"   Variáveis: m = número de módulos; C0 = {formatar(CONSUMO_BASE_KW, 1)} kW (consumo fixo); "
          f"a = {formatar(CONSUMO_POR_MODULO_KW, 1)} kW por módulo; b = {formatar(CONSUMO_ESCALA_KW, 2)} kW (custo de coordenação).")
    modulos_atuais = len(rede["ordem"])
    print(f"   Calibração: com m = {modulos_atuais} o modelo dá {formatar(consumo_modelo(modulos_atuais), 1)} kW, "
          f"e a soma real dos módulos é {formatar(consumo_total(rede), 1)} kW.")
    cabecalho_marginal = "C'(m) kW/mód"
    print(f"   {'MÓDULOS':>9}{'C(m) kW':>10}{cabecalho_marginal:>15}{'c(m) kW/mód':>14}")
    for m in [6, 9, 12, 15, 18]:
        print(f"   {m:>9}{formatar(consumo_modelo(m), 1):>10}{formatar(consumo_marginal(m), 1):>15}"
              f"{formatar(consumo_medio(m), 2):>14}")
    analitico, por_busca = tamanho_otimo()
    print(f"   Otimização: c'(m) = -C0/m^2 + b = 0 dá m* = raiz(C0/b) = {formatar(analitico, 1)} módulos "
          f"(a busca de 1 a 40 confirma: {por_busca}).")
    print(f"   Nesse ponto o consumo médio é o menor: {formatar(consumo_medio(por_busca), 2)} kW por módulo.")
    print("   Análise: no começo, crescer dilui o consumo fixo (média cai); depois, a coordenação pesa mais")
    print("   (média sobe). No mínimo, o consumo marginal C'(m) é igual à média c(m).")
    print(f"   Na colônia: hoje o próximo módulo acrescenta {formatar(consumo_marginal(modulos_atuais), 1)} kW; "
          f"expandir até cerca de {por_busca} módulos é o crescimento mais eficiente.")
    print()

    print("MODELO 3 - ARMAZENAMENTO AO LONGO DO TEMPO")
    print("   Fórmula: b(t) = b0 + (G - C).t  (limitado entre 0 e a capacidade)     Derivada: b'(t) = G - C  [kW]")
    print("   Variáveis: b = energia armazenada (kWh); t = horas; G = geração (kW); C = consumo (kW).")
    deposito = achar_modulo_por_tipo(rede, "armazenamento")
    capacidade = rede["modulos"][deposito]["capacidade"]
    geracao = geracao_total(rede)
    consumo = consumo_total(rede)
    print(f"   Dados: capacidade {formatar(capacidade, 0)} kWh, G = {formatar(geracao, 1)} kW, C = {formatar(consumo, 1)} kW "
          f"(saldo {formatar(geracao - consumo, 1)} kW: o armazenamento carrega).")
    geracao_baixa = geracao * 0.6
    saldo = geracao_baixa - consumo
    niveis = evoluir_armazenamento(capacidade, capacidade, saldo, 24)
    print(f"   Cenário: geração cai para 60% ({formatar(geracao_baixa, 1)} kW), saldo {formatar(saldo, 1)} kW por hora")
    print("   (modelo simples, sem contar as perdas da rede; a simulação de escassez conta as perdas e dá menos horas).")
    linha = "   Nível (kWh) a cada 3 h: "
    for hora in range(0, 25, 3):
        linha = linha + formatar(niveis[hora], 0) + "  "
    print(linha)
    if saldo < 0:
        print(f"   Autonomia: t = b0 / (C - G) = {formatar(capacidade, 0)} / {formatar(-saldo, 1)} = "
              f"{formatar(capacidade / -saldo, 1)} horas.")
    print("   Análise: b(t) é uma reta cuja inclinação é o saldo de energia. Saldo negativo esvazia o armazenamento")
    print("   em tempo finito. Por isso, módulos de baixa prioridade devem ser racionados antes de a reserva acabar.")


# ======================================================================================
# SEÇÃO 7: eficiência operacional, sustentabilidade e governança (ESG)
# ======================================================================================

def calcular_diametro(rede):
    """ PROTÓTIPO: calcular_diametro(rede: dict): int
    Diâmetro da rede: o maior número mínimo de saltos entre dois módulos (BFS a partir de cada um). """

    maior = 0
    for origem in rede["ordem"]:
        niveis = bfs(rede, origem, [], [])[1]
        for codigo in niveis:
            if niveis[codigo] > maior:
                maior = niveis[codigo]
    return maior


def calcular_eficiencia(rede):
    """ PROTÓTIPO: calcular_eficiencia(rede: dict): dict
    Calcula os indicadores de eficiência operacional da rede em um dicionário. A perda de
    distribuição é a energia que sai da geração além do consumo, usando a rota de menor perda. """

    n = len(rede["ordem"])
    m = len(rede["arestas"])
    fonte = achar_modulo_por_tipo(rede, "geracao")
    bloqueados = modulos_fora_de_operacao(rede)
    consumo = consumo_total(rede)
    perdas = 0.0
    for destino, caminho, distancia, perda_pct, tempo in plano_de_rotas(rede, fonte, "perda", bloqueados, []):
        if len(caminho) > 0:
            eficiencia = 1 - perda_pct / 100
            perdas = perdas + rede["modulos"][destino]["consumo"] * (1 / eficiencia - 1)
    return {
        "modulos": n,
        "conexoes": m,
        "densidade": 2 * m / (n * (n - 1)),
        "grau_medio": 2 * m / n,
        "diametro": calcular_diametro(rede),
        "consumo": consumo,
        "geracao": geracao_total(rede),
        "perdas": perdas,
        "eficiencia_global": consumo / (consumo + perdas) * 100,
        "criticas": len(conexoes_criticas(rede)),
    }


def mostrar_eficiencia(rede):
    """ PROTÓTIPO: mostrar_eficiencia(rede: dict): None
    Mostra os indicadores de eficiência operacional com a fórmula de cada um e a interpretação. """

    titulo("EFICIÊNCIA OPERACIONAL DA REDE")
    ind = calcular_eficiencia(rede)
    print(f"Módulos (n): {ind['modulos']} | conexões (m): {ind['conexoes']}")
    print(f"Densidade = 2.m / (n.(n-1)) = {formatar(ind['densidade'], 2)}   (1 seria todos ligados a todos)")
    print(f"Grau médio = 2.m / n = {formatar(ind['grau_medio'], 2)} conexões por módulo")
    print(f"Diâmetro = {ind['diametro']} saltos (maior distância entre dois módulos, por BFS)")
    print(f"Geração: {formatar(ind['geracao'], 1)} kW | consumo: {formatar(ind['consumo'], 1)} kW | "
          f"saldo: {formatar(ind['geracao'] - ind['consumo'], 1)} kW")
    print(f"Perda de distribuição (rotas de menor perda): {formatar(ind['perdas'], 1)} kW")
    print(f"Eficiência global = consumo / (consumo + perdas) = {formatar(ind['eficiencia_global'], 1)}%")
    print(f"Conexões críticas: {ind['criticas']}")
    print()
    print("INTERPRETAÇÃO")
    if ind["geracao"] - ind["consumo"] - ind["perdas"] >= 0:
        print("   - A geração cobre o consumo e as perdas: o armazenamento recarrega e a colônia opera com folga.")
    else:
        print("   - A geração não cobre consumo e perdas: a reserva do armazenamento está sendo usada.")
    if ind["criticas"] > 0:
        print("   - Há conexões críticas: um único cabo rompido isola módulos. Falta redundância.")
    else:
        print("   - Toda conexão tem caminho alternativo.")
    if ind["densidade"] < 0.5:
        print("   - A densidade é baixa: poucas conexões economizam cabo, mas reduzem as rotas alternativas.")


def piores_conexoes(rede, quantidade):
    """ PROTÓTIPO: piores_conexoes(rede: dict, quantidade: int): list[tuple]
    Lista as conexões que mais perdem energia: tuplas (origem, destino, distância, tipo, perda %,
    perda % se fosse cabo principal). """

    linhas = []
    for origem, destino, distancia, tipo, tempo in rede["arestas"]:
        atual = perda_percentual(distancia, COEFICIENTE_PERDA[tipo])
        como_principal = perda_percentual(distancia, COEFICIENTE_PERDA["principal"])
        linhas.append((origem, destino, distancia, tipo, atual, como_principal))
    ordenadas = ordenar(linhas, 4, True)
    primeiras = []
    for i in range(min(quantidade, len(ordenadas))):
        primeiras.append(ordenadas[i])
    return primeiras


def ranking_criticidade(rede):
    """ PROTÓTIPO: ranking_criticidade(rede: dict): list[tuple]
    Ordena os módulos pelo índice de criticidade, do mais ao menos crítico: tuplas (código, índice). """

    lista = []
    for codigo in rede["ordem"]:
        lista.append((codigo, criticidade(rede, codigo)))
    return ordenar(lista, 1, True)


def mostrar_esg(rede):
    """ PROTÓTIPO: mostrar_esg(rede: dict): None
    Análise de sustentabilidade e governança da infraestrutura, calculada com os dados da rede. """

    titulo("SUSTENTABILIDADE E GOVERNANÇA (ESG)")
    ind = calcular_eficiencia(rede)
    fonte = achar_modulo_por_tipo(rede, "geracao")

    print("1) USO SUSTENTÁVEL DE ENERGIA E REDUÇÃO DE DESPERDÍCIOS")
    print(f"   - A colônia gera energia renovável ({nome_do(rede, fonte)}) e perde {formatar(ind['perdas'], 1)} kW "
          f"na distribuição ({formatar(100 - ind['eficiencia_global'], 1)}% do que sai da geração).")
    linhas, economia = comparar_rotas(rede, achar_modulo_por_tipo(rede, "armazenamento"), modulos_fora_de_operacao(rede))
    print(f"   - Escolher rotas pela menor perda (e não pelos menos saltos) poupa {formatar(economia, 2)} kW.")
    print("   - Cabos com mais desperdício, e quanto cairia se fossem cabos principais:")
    for origem, destino, distancia, tipo, atual, como_principal in piores_conexoes(rede, 3):
        print(f"       {origem} - {destino} ({formatar(distancia, 0)} m, {tipo}): "
              f"{formatar(atual, 1)}% -> {formatar(como_principal, 1)}%")
    limite = distancia_limite(10, COEFICIENTE_PERDA["secundario"])
    acima = []
    for origem, destino, distancia, tipo, tempo in rede["arestas"]:
        if tipo == "secundario" and distancia > limite:
            acima.append(origem + "-" + destino)
    if len(acima) > 0:
        print(f"   - Cabos secundários acima do limite de 10% de perda ({formatar(limite, 0)} m): {', '.join(acima)}.")
    print()

    print("2) EXPANSÃO ORGANIZADA DA COLÔNIA")
    analitico, ideal = tamanho_otimo()
    modulos_atuais = len(rede["ordem"])
    print(f"   - O modelo de consumo indica {ideal} módulos como tamanho de menor consumo médio; hoje são {modulos_atuais}.")
    print(f"   - O próximo módulo acrescenta {formatar(consumo_marginal(modulos_atuais), 1)} kW: a geração precisa crescer antes.")
    propostas = propor_conexoes(rede)
    if len(propostas) > 0:
        print("   - Antes de expandir, criar redundância. Cabos sugeridos para eliminar conexões críticas:")
        for a, b, distancia in propostas:
            print(f"       {a} - {b}: cerca de {formatar(distancia, 0)} m")
    print()

    print("3) PRIORIZAÇÃO DE SISTEMAS CRÍTICOS")
    print("   Índice de criticidade (50% prioridade, 30% conexões, 20% comunicação), os cinco primeiros:")
    ranking = ranking_criticidade(rede)
    for i in range(5):
        codigo, indice = ranking[i]
        print(f"       {i + 1}. {codigo} - {nome_do(rede, codigo):<26} {formatar(indice, 1)}")
    print("   Esses módulos recebem monitoramento, manutenção preventiva e energia garantida primeiro.")
    print()

    print("4) GOVERNANÇA TECNOLÓGICA")
    print("   Critérios para as decisões automáticas do sistema:")
    print("   - Vida humana primeiro: módulos de prioridade 5 (habitação, saúde, oxigênio, controle) são atendidos antes.")
    print("   - Transparência: toda decisão é registrada com o critério usado (registro abaixo).")
    print("   - Controle humano: as simulações não alteram os arquivos; mudanças na rede pedem confirmação.")
    print("   - Auditoria: dados e regras ficam em arquivos e constantes legíveis, que qualquer pessoa pode conferir.")
    print("   Registro de decisões desta sessão:")
    if len(rede["registro"]) == 0:
        print("       (nenhuma decisão ainda: rode uma simulação, uma otimização ou uma expansão)")
    for numero, acao, motivo in rede["registro"]:
        print(f"       {numero}. {acao} - {motivo}")


# ======================================================================================
# SEÇÃO 8: menu de terminal
# ======================================================================================

def ler_texto(mensagem):
    """ PROTÓTIPO: ler_texto(mensagem: str): str
    Mostra a mensagem, lê o que a pessoa digitou e tira os espaços das pontas. """

    return input(mensagem).strip()


def listar_modulos(rede):
    """ PROTÓTIPO: listar_modulos(rede: dict): None
    Mostra a lista numerada de módulos, para a pessoa escolher pelo número ou pelo código. """

    for i in range(len(rede["ordem"])):
        codigo = rede["ordem"][i]
        modulo = rede["modulos"][codigo]
        print(f"   {i + 1}. {codigo} - {nome_do(rede, codigo):<26} [{NOMES_STATUS[modulo['status']]}]")


def escolher_modulo(rede, mensagem, padrao):
    """ PROTÓTIPO: escolher_modulo(rede: dict, mensagem: str, padrao: str): str | None
    Mostra a lista e lê o módulo escolhido (número ou código). Enter escolhe o padrão, se houver.
    Devolve o código ou None, depois de explicar o erro. """

    listar_modulos(rede)
    if padrao != "":
        mensagem = mensagem + " (Enter = " + padrao + ")"
    texto = ler_texto(mensagem + ": ")
    if texto == "" and padrao != "":
        return padrao
    codigo = buscar_modulo(rede, texto)
    if codigo is None:
        print("ERRO: módulo não encontrado. Digite o número da lista (1 a " + str(len(rede["ordem"]))
              + ") ou o código, como ARM.")
    return codigo


def escolher_criterio():
    """ PROTÓTIPO: escolher_criterio(): str | None
    Pergunta qual critério de peso usar. Enter escolhe a menor distância. """

    print("Critérios: 1 = menor distância | 2 = menor perda de energia | 3 = menor tempo")
    texto = ler_texto("Critério (Enter = 1): ")
    if texto == "" or texto == "1":
        return "distancia"
    if texto == "2":
        return "perda"
    if texto == "3":
        return "tempo"
    print("ERRO: critério inválido. Digite 1, 2 ou 3.")
    return None


def opcao_visualizar(rede):
    """ PROTÓTIPO: opcao_visualizar(rede: dict): None
    Opção 1: mostra a rede (mapa, conexões, lista e matriz de adjacência). """

    visualizar_rede(rede)


def opcao_consultar(rede):
    """ PROTÓTIPO: opcao_consultar(rede: dict): None
    Opção 2: consulta os dados de um módulo. """

    titulo("CONSULTAR MÓDULO")
    codigo = escolher_modulo(rede, "Módulo", "")
    if codigo is not None:
        mostrar_modulo(rede, codigo)


def opcao_caminho(rede):
    """ PROTÓTIPO: opcao_caminho(rede: dict): None
    Opção 3: caminho mínimo entre dois módulos pelo Dijkstra, com o critério escolhido. """

    titulo("CAMINHO MÍNIMO (DIJKSTRA)")
    print("Origem da energia:")
    origem = escolher_modulo(rede, "Origem", "ARM")
    if origem is None:
        return
    print("Destino:")
    destino = escolher_modulo(rede, "Destino", "")
    if destino is None:
        return
    if origem == destino:
        print("AVISO: origem e destino são o mesmo módulo, não há caminho a percorrer.")
        return
    criterio = escolher_criterio()
    if criterio is None:
        return
    print()
    print("De " + nome_do(rede, origem) + " até " + nome_do(rede, destino))
    mostrar_caminho(rede, origem, destino, criterio, modulos_fora_de_operacao(rede), [])
    custo, caminho = caminho_minimo(rede, origem, destino, criterio, modulos_fora_de_operacao(rede), [])
    if custo is not None:
        registrar_decisao(rede, "Caminho " + origem + " -> " + destino, NOMES_CRITERIO[criterio])


def opcao_explorar(rede):
    """ PROTÓTIPO: opcao_explorar(rede: dict): None
    Opção 4: explora a rede com BFS e DFS a partir de um módulo. """

    titulo("EXPLORAR A REDE (BFS E DFS)")
    origem = escolher_modulo(rede, "Módulo de partida", "CTR")
    if origem is None:
        return
    if origem in modulos_fora_de_operacao(rede):
        print("AVISO: esse módulo está em manutenção e não participa da rede agora.")
        return
    explorar_rede(rede, origem, modulos_fora_de_operacao(rede))


def opcao_criticas(rede):
    """ PROTÓTIPO: opcao_criticas(rede: dict): None
    Opção 5: conexões e módulos críticos. """

    mostrar_criticas(rede)


def opcao_otimizar(rede):
    """ PROTÓTIPO: opcao_otimizar(rede: dict): None
    Opção 6: otimização de rotas a partir de um módulo. """

    titulo("OTIMIZAR ROTAS DE DISTRIBUIÇÃO")
    origem = escolher_modulo(rede, "Origem da energia", "ARM")
    if origem is None:
        return
    if origem in modulos_fora_de_operacao(rede):
        print("AVISO: esse módulo está em manutenção e não pode enviar energia.")
        return
    mostrar_otimizacao(rede, origem, modulos_fora_de_operacao(rede))


def opcao_falha(rede):
    """ PROTÓTIPO: opcao_falha(rede: dict): None
    Opção 7: simulações operacionais (rompimento de cabo, módulo fora, mudança de situação, novo cabo). """

    titulo("SIMULAR SITUAÇÕES OPERACIONAIS")
    print("1 - Romper uma conexão")
    print("2 - Tirar um módulo de operação (simulação pontual)")
    print("3 - Mudar a situação de um módulo (ativo, alerta ou manutenção)")
    print("4 - Criar uma conexão nova para dar redundância")
    escolha = ler_texto("Escolha: ")
    if escolha == "1":
        print("Primeiro módulo da conexão:")
        a = escolher_modulo(rede, "Módulo A", "")
        if a is None:
            return
        print("Segundo módulo da conexão:")
        b = escolher_modulo(rede, "Módulo B", "")
        if b is None:
            return
        if b not in rede["adjacencia"][a]:
            print("ERRO: não existe cabo direto entre " + a + " e " + b + ". Veja as conexões na opção 1.")
            return
        mostrar_falha(rede, "ARM", [], [(a, b)], "conexão " + a + " - " + b + " rompida")
    elif escolha == "2":
        codigo = escolher_modulo(rede, "Módulo que vai parar", "")
        if codigo is None:
            return
        origem = "ARM"
        if codigo == origem:
            origem = achar_modulo_por_tipo(rede, "geracao")
            print("AVISO: como o ARM é o que para, a distribuição parte do módulo de geração.")
        mostrar_falha(rede, origem, [codigo], [], "módulo " + codigo + " fora de operação")
    elif escolha == "3":
        codigo = escolher_modulo(rede, "Módulo", "")
        if codigo is None:
            return
        print("Situações: 1 = ativo | 2 = em alerta | 3 = em manutenção")
        nova = ler_texto("Nova situação: ")
        situacoes = {"1": "ativo", "2": "alerta", "3": "manutencao"}
        if nova not in situacoes:
            print("ERRO: situação inválida. Digite 1, 2 ou 3.")
            return
        antiga = rede["modulos"][codigo]["status"]
        rede["modulos"][codigo]["status"] = situacoes[nova]
        print("OK: " + codigo + " mudou de " + NOMES_STATUS[antiga] + " para " + NOMES_STATUS[situacoes[nova]] + " (só nesta sessão).")
        registrar_decisao(rede, "Situação de " + codigo + " alterada para " + NOMES_STATUS[situacoes[nova]], "ação do operador")
    elif escolha == "4":
        propostas = propor_conexoes(rede)
        if len(propostas) == 0:
            print("Não há conexões críticas: a rede já tem redundância.")
            return
        print("Conexões novas sugeridas para eliminar pontos únicos de falha:")
        for i in range(len(propostas)):
            print(f"   {i + 1}. {propostas[i][0]} - {propostas[i][1]} (cerca de {formatar(propostas[i][2], 0)} m)")
        numero = ler_texto("Qual criar? (número, ou Enter para cancelar): ")
        if numero.isdigit() and 1 <= int(numero) <= len(propostas):
            a, b, distancia = propostas[int(numero) - 1]
            adicionar_conexao(rede, a, b, distancia)
            print("OK: conexão " + a + " - " + b + " criada (só nesta sessão). Veja o efeito na opção 5.")
        else:
            print("Nenhuma conexão criada.")
    else:
        print("ERRO: opção inválida. Digite 1, 2, 3 ou 4.")


def opcao_escassez(rede):
    """ PROTÓTIPO: opcao_escassez(rede: dict): None
    Opção 8: simula a queda da geração e o racionamento por prioridade. """

    titulo("SIMULAR ESCASSEZ DE ENERGIA")
    texto = ler_texto("Geração disponível, em % da capacidade (0 a 100, Enter = 60): ")
    if texto == "":
        texto = "60"
    if not texto.isdigit() or int(texto) > 100:
        print("ERRO: digite um número inteiro de 0 a 100.")
        return
    mostrar_escassez(rede, int(texto) / 100)


def opcao_modelagem(rede):
    """ PROTÓTIPO: opcao_modelagem(rede: dict): None
    Opção 9: modelagem matemática. """

    mostrar_modelagem(rede)


def opcao_eficiencia(rede):
    """ PROTÓTIPO: opcao_eficiencia(rede: dict): None
    Opção 10: eficiência operacional. """

    mostrar_eficiencia(rede)


def opcao_esg(rede):
    """ PROTÓTIPO: opcao_esg(rede: dict): None
    Opção 11: sustentabilidade e governança. """

    mostrar_esg(rede)


def opcao_demonstracao(rede):
    """ PROTÓTIPO: opcao_demonstracao(rede: dict): None
    Opção 12: o exemplo clássico, enviar energia do armazenamento até o suporte médico. """

    mostrar_todos_os_criterios(rede, "ARM", "MED", modulos_fora_de_operacao(rede))
    registrar_decisao(rede, "Caminho ARM -> MED", "comparação dos três critérios")


# Cada opção do menu é uma tupla (número, texto na tela, função que executa)
OPCOES = [
    ("1", "Visualizar a rede da colônia", opcao_visualizar),
    ("2", "Consultar um módulo", opcao_consultar),
    ("3", "Caminho mínimo entre dois módulos (Dijkstra)", opcao_caminho),
    ("4", "Explorar a rede (BFS e DFS)", opcao_explorar),
    ("5", "Conexões e módulos críticos", opcao_criticas),
    ("6", "Otimizar as rotas de distribuição de energia", opcao_otimizar),
    ("7", "Simular situações operacionais (falhas, situação, expansão)", opcao_falha),
    ("8", "Simular escassez de energia", opcao_escassez),
    ("9", "Modelagem matemática", opcao_modelagem),
    ("10", "Eficiência operacional", opcao_eficiencia),
    ("11", "Sustentabilidade e governança (ESG)", opcao_esg),
    ("12", "Demonstração: energia do Armazenamento até o Suporte Médico", opcao_demonstracao),
    ("0", "Sair", None),
]


def mostrar_menu():
    """ PROTÓTIPO: mostrar_menu(): None
    Imprime o menu principal. """

    print()
    print("-" * 66)
    print("SIGIC - AURORA SIGER | MENU PRINCIPAL")
    print("-" * 66)
    for numero, texto, funcao in OPCOES:
        print(f"{numero:>3} - {texto}")


def main():
    """ PROTÓTIPO: main(): None
    Carrega os dados e repete o menu até a pessoa escolher sair. """

    print("SIGIC - Sistema Inteligente de Gerenciamento da Infraestrutura da Colônia")
    rede, erros = carregar_rede()
    if rede is None:
        print("ERRO: " + erros[0])
        print("Confira se a pasta arquivos_auxiliares/ está ao lado do codigo_fonte.py.")
        return
    print(f"Dados carregados: {len(rede['ordem'])} módulos e {len(rede['arestas'])} conexões.")
    if len(erros) > 0:
        print("AVISO: " + str(len(erros)) + " linha(s) dos arquivos foram recusadas pela validação:")
        for erro in erros:
            print("   " + erro)

    sair = False
    while not sair:
        mostrar_menu()
        escolha = ler_texto("Escolha uma opção: ")
        if escolha == "0":
            sair = True
        else:
            executada = False
            for numero, texto, funcao in OPCOES:
                if escolha == numero and funcao is not None:
                    funcao(rede)
                    executada = True
            if not executada:
                print("ERRO: opção inválida. Digite um número de 0 a 12.")
    print("Até logo! Os dados simulados voltam ao início na próxima execução.")


if __name__ == "__main__":
    main()
