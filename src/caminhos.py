""" Caminhos mínimos na rede do SIGIC com o algoritmo de Dijkstra, nos três
 critérios de peso (menor distância, menor perda de energia e menor tempo). """

import math
from constantes import CRITERIOS, POSICAO_CRITERIO, NOMES_CRITERIO, INFINITO
from dados import nome_do
from consultas import formatar, titulo
from exploracao import vizinhos_validos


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
