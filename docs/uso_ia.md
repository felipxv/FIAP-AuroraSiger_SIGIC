# Uso de Inteligência Artificial no SIGIC (Aurora Siger, Fase 4)

A atividade integradora permite o uso de IA, desde que o aluno compreenda, teste e justifique o que entrega. Este arquivo registra como ela foi usada e como os resultados foram verificados.

## Ferramentas

- **Claude** (Anthropic), em conversa com o aluno, com apoio de ferramentas para revisar e executar código de teste.

## Como a IA apoiou o desenvolvimento

| Etapa        | Apoio da IA                                                                                                                                      | Decisão do aluno                                                                                                                                                                                 |
| ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Código       | Revisou as primeiras versões dos módulos em `src/` (leitura e validação dos arquivos, BFS, DFS, Dijkstra, otimização, simulações, modelos, indicadores e menu) | Aceitei as funções propostas, mas corrigi a ordem das chamadas no menu, realoquei a validação de arquivos para o início, dividi o código em módulos dentro de `src/` e melhorei comentários e nomes de variáveis. |
| Dados        | Gerou os módulos e as conexões **fictícios** de `arquivos_auxiliares/`                                                                           | Aceitei as sugestões, mas ajustei nomes, quantidades e valores para caber na temática da colônia, mantendo o caráter fictício e os pesos pedidos.                                                |
| Testes       | Sugeriu cenários de `src/testes.py` e rodou testes com entradas aleatórias no menu                                                                   | Usei os testes propostos e acrescentei validações de arquivos vazios, dados fora da faixa e diferentes tamanhos de entrada para cobrir cenários extremos.                                        |
| Documentação | Escreveu o rascunho do `README.md` e deste arquivo                                                                                               | Aceitei o rascunho, mas complementei a explicação de cada função, adicionei os gráficos gerados e corrigi os detalhes de execução e resultados.                                                  |

## Como os resultados foram verificados

**Pela IA, durante o desenvolvimento**

- Os 10 grupos de testes automáticos de `src/testes.py` passaram (carga dos arquivos, validação de linhas, lista e matriz de adjacência, BFS e DFS, Dijkstra nos três critérios, conexões críticas, modelos, eficiência, escassez e expansão).
- O menu foi executado com 400 sequências de entradas aleatórias (letras, números fora da faixa, campos vazios, textos longos), a partir de outra pasta, sem nenhum erro do Python.
- Cada etapa do código (cada commit) foi executada sozinha para garantir que o repositório funciona em qualquer ponto do histórico.
- Os números dos documentos (perdas, eficiência, tamanho ideal, autonomia, ranking) foram gerados pelo próprio programa.
- O código foi revisado para usar só o que o enunciado pede: Python básico, listas, matrizes, tuplas, dicionários e as bibliotecas padrão `math` e `os`.

**Pelo aluno**

- [ ] Executei `python src/sistema.py` e percorri todas as opções do menu.
- [ ] Executei `python src/testes.py` e todos os testes passaram.
- [ ] Alterei um valor (por exemplo o `COEFICIENTE_PERDA` ou uma distância em `conexoes.csv`) e vi o efeito nas rotas.
- [ ] Conferi no papel o caminho ARM → MED e a conta de perda de um cabo.

## Limites e responsabilidade

- A IA pode errar. Por isso o código foi testado e tudo foi revisado pelos alunos.
- Todos os dados do projeto são fictícios. Nenhum dado pessoal foi informado à IA.
- O aluno é responsável pelo código, pelas análises e pelas escolhas descritas no README e na documentação.
