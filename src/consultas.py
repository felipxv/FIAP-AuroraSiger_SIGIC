""" Consultas, visualização da rede (mapa, conexões, lista e matriz de adjacência),
 índice de criticidade de cada módulo e utilitários de formatação para a tela. """

import math
from constantes import (NOMES_STATUS, COEFICIENTE_PERDA, NOMES_CRITERIO,
                        POS_X, POS_Y, PESO_PRIORIDADE, PESO_CONEXOES, PESO_COMUNICACAO)
from dados import nome_do, montar_matriz, grau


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
