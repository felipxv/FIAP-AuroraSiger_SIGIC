""" Eficiência operacional, sustentabilidade e governança (ESG) do SIGIC:
 densidade, grau médio, diâmetro, perdas de distribuição, ranking de criticidade
 e análise ESG calculada a partir dos dados da rede. """

from constantes import COEFICIENTE_PERDA
from dados import (nome_do, ordenar, modulos_fora_de_operacao,
                   achar_modulo_por_tipo, geracao_total, consumo_total)
from consultas import formatar, titulo, criticidade
from exploracao import bfs, conexoes_criticas
from simulacoes import plano_de_rotas, comparar_rotas, propor_conexoes
from modelagem import perda_percentual, distancia_limite, consumo_marginal, tamanho_otimo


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
