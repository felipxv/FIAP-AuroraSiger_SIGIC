""" Modelagem matemática do SIGIC: perda de energia na transmissão (exponencial e
 derivada), crescimento do consumo e tamanho ideal da colônia (otimização) e
 evolução do armazenamento ao longo do tempo. """

import math
from constantes import (COEFICIENTE_PERDA, CONSUMO_BASE_KW,
                        CONSUMO_POR_MODULO_KW, CONSUMO_ESCALA_KW)
from dados import achar_modulo_por_tipo, geracao_total, consumo_total
from consultas import formatar, titulo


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
