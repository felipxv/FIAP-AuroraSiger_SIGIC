""" Exploração da rede do SIGIC com busca em largura (BFS, usando fila), busca em
 profundidade (DFS, usando pilha) e identificação de conexões críticas (pontes) e
 módulos críticos (pontos de articulação). """

from dados import nome_do
from consultas import formatar, titulo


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
