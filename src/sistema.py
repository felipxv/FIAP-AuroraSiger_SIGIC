""" SIGIC: Sistema Inteligente de Gerenciamento da Infraestrutura da Colônia (missão Aurora Siger).
 Este arquivo só cuida da conversa com o operador (menu, perguntas e mensagens). As constantes
 ficam em constantes.py, a validação em validacao.py, a leitura e a rede em dados.py, a visualização
 e consultas em consultas.py, BFS/DFS e pontos críticos em exploracao.py, Dijkstra em caminhos.py,
 otimização e simulações em simulacoes.py, os modelos matemáticos em modelagem.py e a eficiência e
 governança (ESG) em indicadores.py.

 Como executar (na pasta do projeto):  python src/sistema.py """

from constantes import NOMES_STATUS, NOMES_CRITERIO
from dados import (carregar_rede, nome_do, modulos_fora_de_operacao,
                   registrar_decisao, achar_modulo_por_tipo)
from consultas import formatar, titulo, visualizar_rede, buscar_modulo, mostrar_modulo
from exploracao import explorar_rede, mostrar_criticas
from caminhos import caminho_minimo, mostrar_caminho, mostrar_todos_os_criterios
from simulacoes import (mostrar_otimizacao, mostrar_falha, mostrar_escassez,
                        propor_conexoes, adicionar_conexao)
from modelagem import mostrar_modelagem
from indicadores import mostrar_eficiencia, mostrar_esg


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
        print("Confira se a pasta arquivos_auxiliares/ está na raiz do projeto (com modulos.csv e conexoes.csv).")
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
