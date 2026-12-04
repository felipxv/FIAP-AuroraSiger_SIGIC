<h1 align="center">FIAP - Faculdade de Informática e Administração Paulista</h1>
<p align="center">
<a href="https://www.fiap.com.br/">
  <img src="assets/logo-fiap.png"
       alt="FIAP - Faculdade de Informática e Administração Paulista"
       width="40%">
</a>
</p>

<h1 align="center">SIGIC: Sistema Inteligente de Gerenciamento da Infraestrutura da Colônia</h1>
<p align="center">Missão Aurora Siger · Fase 4 · Atividade integradora</p>

## Integrantes

- <a href="https://github.com/felipxv">Felipe de Barros Franco</a> RM575777
- <a href="https://github.com/Guilherme-AVVO">Guilherme Santos</a> RM575786

## Descrição

O **SIGIC** representa a infraestrutura de energia da colônia Aurora Siger como um **grafo**: cada módulo (geração, armazenamento, controle, comunicação, saúde, habitação, suporte à vida, agricultura e pesquisa) é um **vértice** e cada cabo entre dois módulos é uma **aresta com pesos** (distância, perda de energia e tempo de transmissão). Sobre esse grafo o programa:

- percorre a rede com **BFS** (largura, usa fila) e **DFS** (profundidade, usa pilha);
- calcula caminhos mínimos com **Dijkstra**, com três critérios: menor distância, menor perda de energia e menor tempo;
- encontra **conexões e módulos críticos** (pontos únicos de falha);
- **otimiza** as rotas de distribuição de energia e compara com a rota de menos saltos;
- **simula** rompimento de cabo, módulo fora de operação, mudança de situação, nova conexão e **escassez de energia** (racionamento por prioridade);
- aplica **três modelos matemáticos** (perda na transmissão, crescimento do consumo com tamanho ideal da colônia e armazenamento ao longo do tempo);
- gera uma análise de **sustentabilidade e governança (ESG)** com os números da própria rede.

Tudo roda no terminal, com Python básico e só as bibliotecas padrão `math` e `os`. Os dados são fictícios e as simulações ficam só na memória (os arquivos nunca são alterados).

### A rede da colônia

| Código | Módulo                             | Prioridade | Consumo (kW) |
| ------ | ---------------------------------- | :--------: | :----------: |
| GER    | Geração de Energia (200 kW)        |     5      |      4       |
| ARM    | Armazenamento de Energia (600 kWh) |     5      |      3       |
| CTR    | Centro de Controle                 |     5      |      18      |
| COM    | Comunicação                        |     4      |      12      |
| MED    | Suporte Médico                     |     5      |      15      |
| HAB    | Habitação                          |     5      |      35      |
| OXI    | Produção de Oxigênio               |     5      |      30      |
| AGR    | Agricultura (em alerta)            |     4      |      28      |
| LAB    | Laboratório Científico             |     2      |      22      |

São 9 módulos e 12 conexões. O diagrama está em [`rede_colonia.pdf`](rede_colonia.pdf).

### Estruturas de dados

| Estrutura                 | Onde                                                                      | Por quê                                                         |
| ------------------------- | ------------------------------------------------------------------------- | --------------------------------------------------------------- |
| Dicionário de dicionários | `adjacencia` e `modulos`                                                  | Acesso direto pelo código do módulo; o vizinho já traz os pesos |
| Lista de listas (matriz)  | `montar_matriz`                                                           | Visualizar a rede e conferir a simetria                         |
| Tupla                     | `fixos = (nome, tipo, x, y)`, arestas e pesos `(distância, perda, tempo)` | Dados que não mudam depois de carregados                        |
| Lista                     | ordem dos módulos, caminhos, registro de decisões                         | Coleção ordenada que cresce                                     |
| Fila / pilha (listas)     | BFS / DFS                                                                 | Visitar por níveis / seguir um ramo até o fim                   |

### Modelagem matemática (resumo)

| Modelo                  | Fórmula                                                             | Resultado na colônia                                                                                             |
| ----------------------- | ------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| Perda na transmissão    | `L(d) = 100·(1 − e^(−k·d))` e `L'(d) = 100·k·e^(−k·d)`              | Cabo secundário perde quase o dobro do principal; limite de 10% de perda: 585 m (principal) e 301 m (secundário) |
| Consumo e tamanho ideal | `C(m) = C₀ + a·m + b·m²`; mínimo do consumo médio em `m* = √(C₀/b)` | `m* = 12` módulos (hoje são 9); o próximo módulo acrescenta 16,8 kW                                              |
| Armazenamento           | `b(t) = b₀ + (G − C)·t`                                             | Com geração em 60%, autonomia de cerca de 12,8 h (modelo simples)                                                |

A eficiência global da rede (consumo / (consumo + perdas)) é de **89,3%**.

### Sustentabilidade e governança (ESG)

A opção 11 do menu calcula, a partir dos dados: uso sustentável de energia e desperdícios (perda de 20,0 kW na distribuição e cabos que mais perdem), expansão organizada (tamanho ideal e cabos de redundância sugeridos), priorização de sistemas críticos (índice de criticidade: CTR, HAB, ARM, MED e OXI) e governança tecnológica (vida humana primeiro, decisões registradas com o critério usado, mudanças na rede com confirmação humana e dados auditáveis).

## Estrutura de pastas

- **`arquivos_auxiliares/`** Bases de dados fictícias da colônia:
  - `modulos.csv`: módulos (vértices) e seus dados operacionais;
  - `conexoes.csv`: conexões (arestas) e seus pesos (distância, tipo de cabo e tempo).

- **`src/`** Código-fonte em Python dividido por responsabilidade:
  - `sistema.py`: menu de terminal e interação com o operador (arquivo executável);
  - `constantes.py`: situações válidas, coeficientes de perda, critérios e parâmetros dos modelos;
  - `validacao.py`: validação das linhas de `modulos.csv` e `conexoes.csv`;
  - `dados.py`: leitura dos arquivos e montagem das estruturas da rede (lista e matriz de adjacência);
  - `consultas.py`: mapa, tabelas, busca de módulos, criticidade e formatação;
  - `exploracao.py`: busca em largura (BFS), busca em profundidade (DFS), pontes e módulos críticos;
  - `caminhos.py`: algoritmo de Dijkstra nos três critérios e reconstrução de rotas;
  - `simulacoes.py`: otimização de rotas, simulações de falhas, escassez de energia e expansão;
  - `modelagem.py`: modelos matemáticos de perda, consumo, tamanho ótimo e armazenamento;
  - `indicadores.py`: eficiência operacional, ranking de criticidade e análise ESG;
  - `testes.py`: testes automáticos.

- **`docs/`** Documentação do projeto:
  - `uso_ia.md`: registro do uso de inteligência artificial.

- **`assets/`** Logo da FIAP usada neste README.

- **`rede_colonia.pdf`** Diagrama da rede da colônia.

- **`README.md`** Este arquivo.

## Links e Observações

### Links do Projeto

- **[Vídeo no YouTube (não listado)](https://youtu.be/D6kfZ53T3oI)** - Apresentação do funcionamento. Infraestrutura, grafo, algoritmos, estruturas, modelagem, ESG e demonstração em Python.

### Decisões Técnicas

> **Lista de adjacência em dicionário** para os algoritmos (acesso direto pelo código) e **matriz** só para visualização. **Dijkstra por varredura linear**, sem fila de prioridade: com 9 módulos o custo O(V²) é irrelevante e o código fica mais simples de explicar. A **perda de energia é aditiva no expoente** (`k·d`), então minimizar a soma ao longo da rota equivale a maximizar a eficiência, e o Dijkstra continua válido. Só `math` e `os` são importados, sem bibliotecas externas.

### Observações Gerais

O sistema é um protótipo com dados fictícios. O uso de IA no projeto está descrito, com o que foi feito pelo aluno, em [`docs/uso_ia.md`](docs/uso_ia.md).

## Como executar o código

**Pré-requisito:** Python 3 (testado com a versão 3.13). Não há nada para instalar.

```bash
git clone https://github.com/felipxv/FIAP-AuroraSiger_SIGIC.git
cd FIAP-AuroraSiger_SIGIC
python src/sistema.py
```

Para rodar os testes automáticos:

```bash
python src/testes.py
```

No Windows, se `python` não funcionar, use `py src/sistema.py` e `py src/testes.py`. Em alguns sistemas o comando é `python3` em vez de `python`.

### Menu

```
 1 - Visualizar a rede da colônia
 2 - Consultar um módulo
 3 - Caminho mínimo entre dois módulos (Dijkstra)
 4 - Explorar a rede (BFS e DFS)
 5 - Conexões e módulos críticos
 6 - Otimizar as rotas de distribuição de energia
 7 - Simular situações operacionais (falhas, situação, expansão)
 8 - Simular escassez de energia
 9 - Modelagem matemática
10 - Eficiência operacional
11 - Sustentabilidade e governança (ESG)
12 - Demonstração: energia do Armazenamento até o Suporte Médico
 0 - Sair
```

### Exemplo de execução (opção 12)

```
CAMINHO MÍNIMO (DIJKSTRA): Armazenamento de Energia -> Suporte Médico
Critério: menor distância (m)
   caminho: ARM -> CTR -> MED
   2 salto(s) | 515 m | perda de 12,65% | 7,3 ms
Critério: menor perda de energia
   caminho: ARM -> HAB -> MED
   2 salto(s) | 540 m | perda de 9,26% | 5,6 ms
Critério: menor tempo de transmissão (ms)
   caminho: ARM -> HAB -> MED
   2 salto(s) | 540 m | perda de 9,26% | 5,6 ms

Atenção: o caminho mais curto NÃO é o que menos perde energia.
```

### Exemplo de simulação (opção 7, romper a conexão ARM–OXI)

```
SIMULAÇÃO DE FALHA: conexão ARM - OXI rompida
  DESTINO  SITUAÇÃO            PERDA ANTES  PERDA DEPOIS   NOVA ROTA
  OXI      DESVIO                     4,5%         21,6%   ARM -> HAB -> AGR -> OXI
Nenhum módulo em operação ficou isolado: a rede tem caminho alternativo.
```

---

## Licença

<img style="height:22px!important;margin-left:3px;vertical-align:text-bottom;" src="https://mirrors.creativecommons.org/presskit/icons/cc.svg?ref=chooser-v1"><img style="height:22px!important;margin-left:3px;vertical-align:text-bottom;" src="https://mirrors.creativecommons.org/presskit/icons/by.svg?ref=chooser-v1"><p xmlns:cc="http://creativecommons.org/ns#" xmlns:dct="http://purl.org/dc/terms/"><a property="dct:title" rel="cc:attributionURL" href="https://github.com/fiap-tutoria/FIAP-PORTFOLIO-AI">TEMPLATE - FIAP PORTFÓLIO AI</a> por <a rel="cc:attributionURL dct:creator" property="cc:attributionName" href="https://fiap.com.br">FIAP</a> está licenciado sobre <a href="http://creativecommons.org/licenses/by/4.0/?ref=chooser-v1" target="_blank" rel="license noopener noreferrer" style="display:inline-block;">Attribution 4.0 International</a>.</p>
