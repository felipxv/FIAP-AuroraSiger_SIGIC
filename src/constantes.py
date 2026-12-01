""" Constantes padronizadas do SIGIC (Aurora Siger): situações dos módulos,
 coeficientes de perda dos cabos, critérios de caminho mínimo, posições da tupla
 de dados fixos e parâmetros dos modelos matemáticos e de criticidade. """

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
