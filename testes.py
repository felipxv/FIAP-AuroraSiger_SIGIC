""" Testes do SIGIC (Aurora Siger): confere, com 'assert', se cada parte do sistema faz o que deveria.
 Cada teste imprime OK, se estiver tudo certo. Se algo falhar, o Python aponta qual conferência falhou.

 Executar na pasta do projeto:  python testes.py
 (este arquivo é só do repositório; o .zip da entrega leva o codigo_fonte.py e a pasta arquivos_auxiliares) """

import math

from codigo_fonte import (carregar_rede, buscar_modulo, montar_matriz, grau, bfs, dfs, dijkstra,
                          caminho_minimo, conexoes_criticas, modulos_criticos, modulos_fora_de_operacao,
                          eficiencia_da_rota, validar_linha_modulo, validar_linha_conexao, formatar,
                          perda_percentual, taxa_de_perda, derivada_numerica, distancia_limite,
                          consumo_modelo, consumo_marginal, consumo_medio, tamanho_otimo,
                          evoluir_armazenamento, calcular_eficiencia, distribuir_energia, propor_conexoes,
                          adicionar_conexao, ranking_criticidade, criticidade, geracao_total, consumo_total,
                          COEFICIENTE_PERDA)


def rede_nova():
    """ PROTÓTIPO: rede_nova(): dict
    Carrega uma rede limpa dos arquivos (cada teste usa a sua, para um não atrapalhar o outro). """

    rede, erros = carregar_rede()
    assert rede is not None and erros == [], "os arquivos da colônia deveriam carregar sem erros"
    return rede


def perda_principal(distancia):
    """ PROTÓTIPO: perda_principal(distancia: float): float
    Perda (%) de um cabo principal, no formato de função de uma variável que a derivada numérica pede. """

    return perda_percentual(distancia, COEFICIENTE_PERDA["principal"])


def perto(a, b, tolerancia):
    """ PROTÓTIPO: perto(a: float, b: float, tolerancia: float): bool
    Diz se dois números reais são praticamente iguais. """

    return abs(a - b) <= tolerancia


def teste_carga_dos_arquivos():
    rede = rede_nova()
    assert len(rede["ordem"]) == 9 and len(rede["arestas"]) == 12
    assert rede["modulos"]["ARM"]["fixos"] == ("Armazenamento de Energia", "armazenamento", 160.0, 0.0)
    assert rede["modulos"]["AGR"]["status"] == "alerta"
    assert geracao_total(rede) == 200.0 and consumo_total(rede) == 167.0
    print("OK  carga dos arquivos, dicionários e tuplas")


def teste_validacao_das_linhas():
    rede = rede_nova()
    assert validar_linha_modulo(["X", "N", "saude", "1", "1", "5", "0", "9", "0", "1", "ativo"], []) == [
        "prioridade deve estar entre 1 e 5"]
    assert validar_linha_modulo(["GER", "N", "geracao", "0", "0", "4", "200", "5", "0", "50", "ativo"], ["GER"]) != []
    assert validar_linha_modulo(["X", "N"], []) != [], "linha com campos faltando deve ser recusada"
    assert validar_linha_conexao(["GER", "XXX", "10", "principal", "1"], rede["modulos"], []) == [
        "módulo inexistente na conexão"]
    assert validar_linha_conexao(["GER", "ARM", "-5", "principal", "1"], rede["modulos"], []) != []
    assert validar_linha_conexao(["GER", "GER", "5", "principal", "1"], rede["modulos"], []) != []
    assert validar_linha_conexao(["GER", "ARM", "5", "principal", "1"], rede["modulos"], [("GER", "ARM")]) != []
    print("OK  validação das linhas inconsistentes dos arquivos")


def teste_representacoes_do_grafo():
    rede = rede_nova()
    assert set(rede["adjacencia"]["ARM"]) == {"GER", "CTR", "HAB", "OXI"}
    assert rede["adjacencia"]["ARM"]["CTR"] == rede["adjacencia"]["CTR"]["ARM"], "grafo não direcionado"
    assert grau(rede, "ARM") == 4 and grau(rede, "COM") == 1
    matriz = montar_matriz(rede, "distancia")
    assert len(matriz) == 9 and len(matriz[0]) == 9
    assert matriz[0][1] == 175.0 and matriz[1][0] == 175.0 and matriz[0][2] is None
    assert buscar_modulo(rede, "3") == "CTR" and buscar_modulo(rede, "ger") == "GER"
    assert buscar_modulo(rede, "zzz") is None and buscar_modulo(rede, "10") is None
    print("OK  lista de adjacência, matriz de adjacência e busca de módulo")


def teste_bfs_e_dfs():
    rede = rede_nova()
    ordem, nivel, pai = bfs(rede, "CTR", [], [])
    assert ordem == ["CTR", "ARM", "COM", "MED", "HAB", "GER", "OXI", "AGR", "LAB"]
    assert nivel["CTR"] == 0 and nivel["ARM"] == 1 and nivel["LAB"] == 2 and pai["GER"] == "ARM"
    visitados, pai_dfs = dfs(rede, "CTR", [], [])
    assert visitados == ["CTR", "ARM", "GER", "HAB", "MED", "AGR", "OXI", "LAB", "COM"]
    assert len(visitados) == len(ordem), "BFS e DFS alcançam os mesmos módulos"
    ordem_sem_arm, nivel2, pai2 = bfs(rede, "GER", ["ARM"], [])
    assert ordem_sem_arm == ["GER"], "com o ARM parado, o GER fica isolado"
    print("OK  BFS (fila) e DFS (pilha)")


def teste_dijkstra():
    rede = rede_nova()
    custo, caminho = caminho_minimo(rede, "ARM", "MED", "distancia", [], [])
    assert caminho == ["ARM", "CTR", "MED"] and custo == 515.0
    custo, caminho = caminho_minimo(rede, "ARM", "MED", "perda", [], [])
    assert caminho == ["ARM", "HAB", "MED"] and perto(1 - math.exp(-custo), 0.0926, 0.0001)
    custo, caminho = caminho_minimo(rede, "ARM", "MED", "tempo", [], [])
    assert caminho == ["ARM", "HAB", "MED"] and perto(custo, 5.6, 0.0001)
    custo, caminho = caminho_minimo(rede, "ARM", "OXI", "distancia", [], [("ARM", "OXI")])
    assert caminho == ["ARM", "HAB", "AGR", "OXI"] and custo == 850.0, "desvio quando o cabo rompe"
    custo, caminho = caminho_minimo(rede, "GER", "LAB", "distancia", ["ARM"], [])
    assert custo is None and caminho == [], "sem rota quando o ARM está parado"
    assert perto(eficiencia_da_rota(rede, ["ARM", "HAB", "MED"]), 0.9074, 0.0001)
    print("OK  Dijkstra nos três critérios, com desvio e sem rota")


def teste_conexoes_e_modulos_criticos():
    rede = rede_nova()
    criticas = conexoes_criticas(rede)
    assert len(criticas) == 2
    assert criticas[0][0][0:2] == ("GER", "ARM") and criticas[0][1] == ["GER"]
    assert criticas[1][0][0:2] == ("CTR", "COM") and criticas[1][1] == ["COM"]
    assert modulos_criticos(rede) == [("ARM", ["CTR", "COM", "MED", "HAB", "OXI", "AGR", "LAB"]), ("CTR", ["COM"])]
    rede["modulos"]["MED"]["status"] = "manutencao"
    assert modulos_fora_de_operacao(rede) == ["MED"]
    print("OK  conexões e módulos críticos (pontes e pontos de articulação)")


def teste_modelos_matematicos():
    k = COEFICIENTE_PERDA["principal"]
    assert perto(perda_percentual(175, k), 3.1009, 0.0001)
    assert perda_percentual(0, k) == 0.0
    assert perda_percentual(100, k) < perda_percentual(200, k)
    assert perto(taxa_de_perda(175, k), derivada_numerica(perda_principal, 175, 0.001), 0.0001)
    assert perto(perda_percentual(distancia_limite(5, k), k), 5.0, 0.0001)
    assert consumo_modelo(0) == 36.0 and perto(consumo_modelo(12), 219.6, 0.0001)
    assert perto(consumo_marginal(12), 18.3, 0.0001) and perto(consumo_medio(12), 18.3, 0.0001)
    assert tamanho_otimo() == (12.0, 12) or tamanho_otimo()[1] == 12
    assert consumo_medio(6) > consumo_medio(12) < consumo_medio(24), "o custo médio tem mínimo em m = 12"
    assert evoluir_armazenamento(600, 300, 33, 3) == [300, 333, 366, 399]
    assert evoluir_armazenamento(600, 10, -50, 3) == [10, 0.0, 0.0, 0.0], "o nível nunca fica negativo"
    print("OK  modelos matemáticos: perda, derivada, consumo e armazenamento")


def teste_eficiencia_e_ranking():
    rede = rede_nova()
    ind = calcular_eficiencia(rede)
    assert ind["modulos"] == 9 and ind["conexoes"] == 12 and ind["diametro"] == 3 and ind["criticas"] == 2
    assert perto(ind["perdas"], 20.04, 0.01) and perto(ind["eficiencia_global"], 89.29, 0.01)
    ranking = ranking_criticidade(rede)
    assert ranking[0][0] == "CTR" and perto(ranking[0][1], 94.0, 0.01)
    assert ranking[1][0] == "HAB" and ranking[2][0] == "ARM"
    assert criticidade(rede, "LAB") < criticidade(rede, "MED")
    print("OK  eficiência operacional e índice de criticidade")


def teste_escassez_e_expansao():
    rede = rede_nova()
    linhas, sobra, faltou = distribuir_energia(rede, 1.0)
    assert faltou <= 0.0001 and perto(sobra, 12.96, 0.01), "com 100% da geração toda a demanda é atendida"
    linhas, sobra, faltou = distribuir_energia(rede, 0.6)
    assert sobra == 0.0 and perto(faltou, 67.04, 0.01), "com 60% faltam 67 kW (consumo mais perdas)"
    atendidos = {}
    for linha in linhas:
        atendidos[linha[0]] = linha[3]
    assert atendidos["HAB"] == 100.0 and atendidos["MED"] == 100.0, "prioridade 5 é atendida primeiro"
    assert 0 < atendidos["COM"] < 100 and atendidos["AGR"] == 0.0 and atendidos["LAB"] == 0.0
    assert propor_conexoes(rede) == [("GER", "OXI", 310.0), ("COM", "MED", 260.0)]
    adicionar_conexao(rede, "GER", "OXI", 310.0)
    assert "OXI" in rede["adjacencia"]["GER"] and "GER" in rede["adjacencia"]["OXI"]
    assert len(conexoes_criticas(rede)) == 1 and len(modulos_criticos(rede)) == 1, "a conexão nova dá redundância"
    print("OK  escassez por prioridade e proposta de nova conexão")


def teste_formatacao():
    assert formatar(1234.5, 1) == "1234,5" and formatar(12.0, 1) == "12,0" and formatar(3.14159, 2) == "3,14"
    print("OK  formatação com vírgula decimal")


def main():
    """ PROTÓTIPO: main(): None
    Roda todos os testes em sequência. """

    teste_carga_dos_arquivos()
    teste_validacao_das_linhas()
    teste_representacoes_do_grafo()
    teste_bfs_e_dfs()
    teste_dijkstra()
    teste_conexoes_e_modulos_criticos()
    teste_modelos_matematicos()
    teste_eficiencia_e_ranking()
    teste_escassez_e_expansao()
    teste_formatacao()
    print("\nTodos os testes passaram.")


if __name__ == "__main__":
    main()
