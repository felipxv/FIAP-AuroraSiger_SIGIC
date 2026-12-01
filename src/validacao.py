""" Regras de validação dos arquivos de entrada do SIGIC (modulos.csv e conexoes.csv).
 Cada função de validação devolve a lista de erros encontrados (lista vazia = linha correta). """

from constantes import STATUS_VALIDOS, COEFICIENTE_PERDA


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
