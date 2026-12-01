""" Otimização de rotas e simulações operacionais do SIGIC: plano de rotas de menor
 perda, comparação com BFS, simulação de falhas (cabos e módulos), escassez de energia
 (racionamento por prioridade) e expansão com redundância. """

import math
from constantes import INFINITO, POS_X, POS_Y
from dados import (nome_do, montar_adjacencia, ordenar, modulos_fora_de_operacao,
                   registrar_decisao, achar_modulo_por_tipo, geracao_total)
from consultas import formatar, titulo
from exploracao import bfs, conexoes_criticas
from caminhos import (dijkstra, reconstruir_caminho, caminho_minimo, somar_pesos,
                      eficiencia_da_rota, formatar_caminho)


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
