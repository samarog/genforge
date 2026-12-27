# GenForge

**Advanced Programming in Python · baseline e melhorias na V2**

The original GenForge uses a genetic algorithm to answer one question. **How should a hero spend 200 attribute points to defeat Gojira as quickly as possible?** Among heroes that win in the same number of turns, the algorithm favors the one that keeps the largest fraction of its starting HP.

Each run evaluates 30 heroes across 51 populations, from G00 to G50. That adds up to **1,530 simulated battles** against the same opponent.

> **Nota sobre versões:** as secções seguintes descrevem o algoritmo **original**, que continua a ser executado por defeito. As funcionalidades opcionais e experiências da **V2** estão documentadas na última secção deste README.

## Run the project

From the repository root, install the package with Python 3.13 or newer.

```sh
python -m pip install -e .
python -m genforge
```

The program prints one line per generation and writes the generation history to
`runs/genforge_experiment.json`. Each run replaces this local JSON file. The
script sets no random seed, so results vary between runs.

## Generate charts and run tests

```sh
python -m pip install -e ".[charts]"
python -m genforge.results_visualizer
python -m unittest discover -s tests -v
```

The visualizer reads the latest local run and writes three PNGs to
`runs/charts/`. The [reference JSON](reference/genforge_experiment.json) and
[reference charts](reference/charts/) are included with the project.

## Read the output

The program prints one line for each generation (G00–G50). The example below
illustrates the output format. **The diagnostic values are illustrative**, not
results from a single measured run; actual results depend on the seed.

```text
G00 | Best: Pimster | Genes: [58, 87, 39, 16] | Fitness: 0.6897 | Average: 0.2198 | Unique fitness (4dp): 21/30 | Fitness SD: 0.1600 | Most common fitness: 4 heroes
G25 | Best: Gonan | Genes: [50, 78, 47, 25] | Fitness: 0.7283 | Average: 0.6906 | Unique fitness (4dp): 9/30 | Fitness SD: 0.0800 | Most common fitness: 16 heroes
G50 | Best: Pimner | Genes: [50, 78, 47, 25] | Fitness: 0.7283 | Average: 0.6923 | Unique fitness (4dp): 6/30 | Fitness SD: 0.0600 | Most common fitness: 21 heroes
```

- **G00 / G25 / G50:** generation number (from 0 to 50).
- **Best:** highest-scoring hero in the generation. Names may change between evaluations, so compare builds using **Genes**.
- **Genes:** attributes `[HP, attack, defense, speed]`; the total is always 200 points.
- **Fitness:** best score in the generation (maximum 1.0000).
- **Average:** average fitness of the 30 heroes.
- **Unique fitness (4dp):** number of different fitness scores in the population, rounded to four decimal places. For example, `9/30` means 9 different scores among 30 heroes.
- **Fitness SD:** standard deviation of the fitness scores. A lower value means the scores are closer together, but does not necessarily mean they are better.
- **Most common fitness:** number of heroes sharing the most frequent fitness score (at four decimal places). This score is not necessarily the best score.

**Important distinction:** different attribute combinations may obtain the same
fitness. The V2 therefore monitors score diversity in the terminal. The
original genetic diversity metric (`unique_genotypes`) is still calculated and
exported to JSON, but is no longer displayed in the console to keep the output
shorter. These diagnostic metrics do not affect selection or combat rules.

When `--adaptive-mutation` is enabled, the line also includes:

- **Mutation max:** maximum number of points that the current mutation may transfer between two attributes (15, 25 or 45; not necessarily the actual number transferred).
- **Stagnation:** consecutive generations without an improvement in the best fitness, used to determine the mutation limit.

The `--crossover` option changes how descendants are generated but does not
introduce any additional per-generation output field. For a reproducible
comparison of configurations, use `--seed 42`.

## How evolution works (baseline mode)

| Setting | Value |
| --- | --- |
| Opponent | Gojira `[75, 60, 40, 25]` |
| Population size | 30 |
| Generational transitions | 50 |
| Elites copied unchanged | 2 |
| Tournament size | 3 |
| Maximum points transferred per mutation | 15 |

1. **Initialize.** Each hero starts with minimum attributes `[50, 1, 1, 1]`. Three random cuts divide the remaining 147 points into four positive amounts. Consequently, initial builds have at least `[51, 2, 2, 2]`. Mutation can reach the lower minimums.
2. **Evaluate.** Each genotype gets a fresh hero and a fresh Gojira. Combat is deterministic, so one battle gives the score for that pairing.
3. **Preserve the elites.** Copy the two highest-scoring builds into the next generation. This keeps the best score from decreasing.
4. **Select and mutate.** For each of the other 28 places, sample three candidates and copy the highest-scoring one. Pick two different attributes and transfer a random 1–15 points, limited by what the source can spare. If the source is at its minimum, the copy stays unchanged.
5. **Repeat** until G50 has been evaluated. In baseline mode, each child inherits from one parent and crossover is disabled. Optional V2 operators are documented below.

## Combat rules

All characters must have four positive integer attributes totaling exactly 200 points. The genetic algorithm applies the additional HP minimum described above.

- Higher speed acts first. The hero wins ties.
- A character with at least twice the opponent's speed gets a second strike at 60% damage before the opponent can respond.
- Defense blocks at most 80% of the attack value. Each strike rounds damage up after applying its multiplier and deals at least 1 HP.
- Defeated characters cannot act. HP stops at zero.
- At the end of turn 10 and every turn thereafter, the hero loses 2 HP if both combatants are still alive. Fatigue can end the battle.

```text
blocked = min(defender.defense, attacker.attack × 0.8)
damage  = max(1, ceil((attacker.attack − blocked) × multiplier))
```

The multiplier is 1 for the first strike and 0.6 for the second.

## Fitness

Let `T` be the number of turns played, `H` the fraction of starting hero HP remaining and `M` the fraction of starting monster HP remaining.

| Outcome | Score |
| --- | --- |
| Defeat | `0.49 × (1 − M)` |
| Victory | `0.5 + 0.5 / T − 0.5 × (1 − H) / (T × (T + 1))` |

Every victory outranks every defeat. A faster win always outranks a slower win. Among defeats, dealing more damage earns a higher score. A one-turn win at full HP scores **1.0**.

## Replay a battle

Run this example from the repository root to inspect the G50 build above. Pass `verbose=True` to print both characters' HP after each turn.

```python
from genforge.battle import Battle
from genforge.hero import Hero
from genforge.monster import Monster

hero = Hero("Pimner", 50, 78, 47, 25)
gojira = Monster("Gojira", 75, 60, 40, 25)
battle = Battle(hero, gojira)
winner = battle.simulate_battle(verbose=True)
print(winner.name, battle.turn, hero.hp, gojira.hp)
# Pimner 2 37 0
```

## Results and limitations (baseline mode)

A separate comparison used seeds 0–99, 1,530 evaluations per run and a constant hero name to isolate the randomness of the search. Random search sampled fresh builds with the same generator and kept the best score seen. The table reports the mean of each run's best score and the number of runs that reached 1.0.

| Search method | Mean best fitness | Perfect runs |
| --- | ---: | ---: |
| Genetic algorithm, 5-point mutation limit | 0.7496 | 7/100 |
| Genetic algorithm, 15-point limit (default) | 0.8180 | 33/100 |
| Random search | 0.9292 | 68/100 |

With the default settings, the average share of heroes that defeated Gojira rose from **9.97% at G00 to 92.63% at G50**. Random search found a perfect build more often. The benchmark was run separately and is outside the standard program output.

The results apply to this opponent. Speed thresholds help explain why small changes can leave fitness unchanged. Against Gojira, every speed from 25 through 49 gives the hero the first strike, but only 50 or more unlocks a second strike. The search can settle on a successful build without finding a perfect one.

## Source files (baseline)

| File | Responsibility |
| --- | --- |
| [genetic_algorithm.py](genforge/genetic_algorithm.py) | Population generation, evaluation, selection and mutation |
| [character.py](genforge/character.py) | Abstract character class, attribute validation, damage and survival |
| [hero.py](genforge/hero.py) and [monster.py](genforge/monster.py) | Concrete character roles and display methods |
| [battle.py](genforge/battle.py) | Turn order, attacks, fatigue and winner |
| [fitness.py](genforge/fitness.py) | Battle outcome validation and scoring |
| [__main__.py](genforge/__main__.py) | Experiment execution, progress reporting and export |
| [results_exporter.py](genforge/results_exporter.py) | JSON export |
| [results_visualizer.py](genforge/results_visualizer.py) | Chart generation |

See the [report](docs/report.md), [benchmark](docs/benchmark.md) and
[historical validation log](docs/test_suite.md) for the academic deliverables.

---

# GenForge V2 — Evolução do algoritmo genético

**Versão complementar.** A V2 mantém o simulador de combate e o algoritmo original como referência, mas acrescenta ferramentas de diagnóstico, crossover aritmético opcional, mutação adaptativa opcional e benchmarks comparativos reproduzíveis. 
Não foram alteradas as classes de combate, as regras de dano, o adversário clássico nem a fórmula de fitness.

## 1. Objetivo e alterações introduzidas

O algoritmo original pode estabilizar em soluções com fitness inferior a 1,0000, mesmo quando existem soluções melhores. 
Além disso, genótipos diferentes podem conduzir a resultados de combate equivalentes e receber a mesma pontuação. 
A V2 foi desenvolvida para **medir melhor esse comportamento** e **experimentar alternativas de pesquisa**, preservando a avaliação original.

| Etapa | Alteração | Para que serve |
| --- | --- | --- |
| **Fase 1** | Diagnóstico da distribuição de fitness | Mede fitness distintas (com 4 casas decimais), desvio-padrão, frequência da pontuação mais comum e vitórias, sem influenciar a seleção. |
| **Fase 2** | Crossover aritmético opcional | Combina atributos de dois progenitores, preservando a soma de 200 pontos e os mínimos dos atributos. |
| **Fase 3** | Benchmark do crossover | Compara o modo original com crossover a 60% e 80%, usando as mesmas sementes e o mesmo orçamento de combates. |
| **Fase 4** | Mutação adaptativa opcional | Aumenta a amplitude máxima da transferência de pontos quando a melhor fitness estagna. |
| **Fase 4B** | Benchmark final | Compara quatro estratégias: original, crossover 60%, adaptativa e combinação das duas. |

**Compatibilidade:** `python -m genforge` mantém o modo original, com seleção por torneio, duas elites e mutação até 15 pontos. 
As opções da V2 são ativadas explicitamente. A informação adicional de diagnóstico é apenas observacional.

## 2. Como funcionam as melhorias

### 2.1. Diagnóstico da fitness

Dois heróis podem ter genes diferentes e vencer em condições equivalentes, recebendo a mesma fitness. Por exemplo, uma vitória num turno sem perder HP recebe sempre **1,0000**. O diagnóstico permite distinguir a **diversidade genética** (combinações de genes distintas) da **diversidade de fitness** (pontuações distintas). Não altera a fórmula nem os critérios de escolha dos melhores indivíduos.

No terminal aparecem os campos `Unique fitness (4dp)`, `Fitness SD` e `Most common fitness`. Retirou-se o indicador `Unique` (genótipos distintos) deixa de ser apresentado no terminal, mas mantém-se no JSON para análise.

### 2.2. Crossover aritmético

Com `--crossover`, os descendentes não elitistas podem ser construídos a partir de dois progenitores. O crossover usa uma combinação ponderada dos atributos, com ajustamento para garantir genes inteiros, soma **200** e limites mínimos. Depois aplica-se a mutação prevista.

A opção `--crossover-rate` indica a probabilidade de utilizar crossover em cada descendente; o valor predefinido, quando ativado, é **0.8**. Os benchmarks estudaram separadamente 60% e 80%. O operador pode aumentar a diversidade, mas não garante maior fitness.

### 2.3. Mutação adaptativa

A mutação continua a transferir pontos entre **dois atributos**, sem criar nem perder pontos. A diferença é o **limite máximo da transferência**, definido segundo o número de gerações consecutivas sem melhoria da melhor fitness:

| Estado da pesquisa | Limite de mutação |
| --- | ---: |
| Funcionamento normal | 15 pontos |
| 5 gerações consecutivas sem melhoria | 25 pontos |
| 10 gerações consecutivas sem melhoria | 45 pontos |
| Nova melhoria da melhor fitness | Regressa a 15 pontos |
| Fitness máxima de 1,0000 atingida | Mantém 15 pontos |

O limite máximo não significa que cada mutação transfira exatamente esse valor. A transferência continua aleatória e limitada pelos pontos disponíveis no atributo doador. Na execução adaptativa são apresentados `Mutation max` e `Stagnation`.

**Importante:** os valores 15/25/45 e os limiares 5/10 são escolhas experimentais desta versão; não são regras novas do combate.

## 3. Executar no CMD do Windows

Todos os comandos seguintes devem ser executados **na pasta raiz do projeto**, onde existe a pasta `genforge/`.

### 3.1. Preparação e testes

```cmd
python -m pip install -e ".[charts]"
python -m unittest discover -s tests -p "test_*.py" -v
```

A última validação da V2 no ambiente Windows registou **109 testes aprovados**, sem erros nem falhas. Para executar apenas os novos grupos de testes:

```cmd
python -m unittest discover -s tests -p "test_fitness_diagnostics.py" -v
python -m unittest discover -s tests -p "test_crossover.py" -v
python -m unittest discover -s tests -p "test_benchmark_crossover.py" -v
python -m unittest discover -s tests -p "test_adaptive_mutation.py" -v
python -m unittest discover -s tests -p "test_benchmark_adaptive_mutation.py" -v
```

### 3.2. Executar cada configuração evolutiva

**Algoritmo original** (sem operadores opcionais):

```cmd
python -m genforge --seed 42
```

**Crossover aritmético a 60%:**

```cmd
python -m genforge --crossover --crossover-rate 0.6 --seed 42
```

**Mutação adaptativa, sem crossover:**

```cmd
python -m genforge --adaptive-mutation --seed 42
```

**Crossover a 60% combinado com mutação adaptativa:**

```cmd
python -m genforge --crossover --crossover-rate 0.6 --adaptive-mutation --seed 42
```

A opção `--seed 42` permite repetir a mesma configuração experimental. Sem `--seed`, a pesquisa usa aleatoriedade não fixada. Em todas estas execuções, o histórico da execução normal é gravado em `runs/genforge_experiment.json` **e substitui o anterior**.

Para gerar os três gráficos da **última execução normal**:

```cmd
python -m genforge.results_visualizer
```

### 3.3. Benchmark do crossover (Fase 3)

```cmd
python -m genforge.benchmark_crossover --seeds 100 --charts
```

Compara original, crossover 60% e crossover 80% usando 100 sementes emparelhadas. Os resultados são gravados em `runs/crossover_benchmark/`, sem modificar o JSON da execução normal.

### 3.4. Benchmark das quatro estratégias (Fase 4B)

Teste rápido, com 5 sementes:

```cmd
python -m genforge.benchmark_adaptive_mutation --seeds 5
```

**Primeira amostra:** sementes 0 a 99:

```cmd
python -m genforge.benchmark_adaptive_mutation --seeds 100 --charts --output runs/adaptive_mutation_benchmark_000_099
```

**Segunda amostra de controlo:** sementes 100 a 199:

```cmd
python -m genforge.benchmark_adaptive_mutation --start-seed 100 --seeds 100 --charts --output runs/adaptive_mutation_benchmark_100_199
```

Cada amostra compara quatro estratégias. Os resultados são guardados em pastas separadas, com `summary.json`, `per_run.csv`, `evolution.csv` e os gráficos `mean_best_fitness.png`, `perfect_runs.png` e `fitness_diversity.png` (quando se usa `--charts`). Para gerar os gráficos, é necessária a dependência opcional `.[charts]`.

### 3.5. Como interpretar o output dos benchmarks no CMD

O benchmark da Fase 4B apresenta uma linha de resumo para cada uma das quatro estratégias e, em seguida, três comparações emparelhadas com o algoritmo original. 
Por exemplo, no teste rápido de **5 sementes (0 a 4)**, foi obtido o seguinte output real:

```text
original               | Mean best: 0.7827 | Perfect: 1/5 | Mean perfect G (successes): 5
crossover_60           | Mean best: 0.7827 | Perfect: 1/5 | Mean perfect G (successes): 6
adaptive_mutation      | Mean best: 1.0000 | Perfect: 5/5 | Mean perfect G (successes): 20.6
crossover_60_adaptive  | Mean best: 1.0000 | Perfect: 5/5 | Mean perfect G (successes): 23.6
crossover_60 vs original | Paired Δ fitness: +0.0000 | Better/equal/worse: 1/3/1
adaptive_mutation vs original | Paired Δ fitness: +0.2173 | Better/equal/worse: 4/1/0
crossover_60_adaptive vs original | Paired Δ fitness: +0.2173 | Better/equal/worse: 4/1/0
Benchmark files exported to: runs\benchmark_validacao_final
```

Este exemplo foi gerado com o comando:

```cmd
python -m genforge.benchmark_adaptive_mutation --seeds 5 --charts --output runs/benchmark_validacao_final
```

**Significado dos campos apresentados:**

- **`original`, `crossover_60`, `adaptive_mutation`, `crossover_60_adaptive`:** identificam, respetivamente, o algoritmo original, o crossover a 60%, a mutação adaptativa isolada e a combinação de crossover com mutação adaptativa.
- **`Mean best`:** média da melhor fitness obtida na geração final de cada execução da estratégia. Quanto mais próxima de `1.0000`, melhor o resultado médio final.
- **`Perfect`:** número de execuções que alcançaram fitness `1.0000`, relativamente ao total de sementes testadas. Por exemplo, `5/5` significa cinco execuções perfeitas em cinco sementes.
- **`Mean perfect G (successes)`:** média da primeira geração em que foi alcançada fitness `1.0000`, **apenas entre as execuções bem-sucedidas**. Por exemplo, `20.6` significa que, nas execuções que tiveram sucesso, a primeira solução perfeita surgiu em média na geração 20,6. Não mede o tempo das execuções que falharam.
- **`Paired Δ fitness`:** diferença média da melhor fitness final face ao algoritmo original, calculada com as **mesmas sementes**. Um valor positivo favorece a estratégia comparada; `+0.0000` indica diferença média nula à precisão apresentada.
- **`Better/equal/worse`:** quantidade de sementes em que a estratégia comparada terminou com fitness superior, igual ou inferior à original. Por exemplo, `4/1/0` representa quatro resultados melhores, um igual e nenhum pior.
- **`Benchmark files exported to`:** diretório onde ficaram guardados os ficheiros e gráficos do benchmark. Não corresponde ao JSON da execução normal (`runs/genforge_experiment.json`).

**Como interpretar este exemplo:** com cinco sementes, a mutação adaptativa isolada e a estratégia combinada atingiram fitness máxima em todas as execuções (`5/5`), enquanto o algoritmo original e o crossover isolado atingiram `1/5`. Apesar de ambas as estratégias adaptativas terem `Mean best: 1.0000`, isso não significa que tenham encontrado a solução perfeita na mesma geração. Os valores de `Mean perfect G` mostram precisamente essa diferença entre as execuções bem-sucedidas.

**Nota metodológica:** cinco sementes são adequadas para uma verificação rápida do funcionamento, mas **não substituem o benchmark principal de 200 sementes** descrito na secção seguinte. 
As percentagens de sucesso e as médias podem variar com a dimensão da amostra e as sementes escolhidas.

## 4. Resultados experimentais consolidados

Foram executadas duas amostras independentes, de **100 sementes cada**, contra o **Gojira clássico** `[75, 60, 40, 25]`. Cada estratégia utilizou 51 populações de 30 indivíduos, isto é, **1 530 combates por execução**. O ensaio completo corresponde a **800 execuções e 1 224 000 combates**.

| Estratégia | Melhor fitness média¹ | Soluções perfeitas / 200 | Taxa de sucesso |
| --- | ---: | ---: | ---: |
| Original | ≈ 0,8425 | 84/200 | 42% |
| Crossover 60% | ≈ 0,8071 | 58/200 | 29% |
| **Mutação adaptativa** | **≈ 0,9990** | **199/200** | **99,5%** |
| Crossover 60% + adaptativa | ≈ 0,9978 | 198/200 | 99% |

¹ Médias consolidadas a partir das médias arredondadas apresentadas no terminal, por amostra de 100 sementes.

Na comparação **emparelhada** das 200 sementes, a mutação adaptativa isolada terminou melhor do que o original em **116** sementes, empatou em **84** e não apresentou pior resultado em nenhuma das sementes observadas.

**Interpretação:** o crossover isolado aumentou a diversidade observada em experiências anteriores, mas não trouxe melhoria consistente da fitness. A mutação adaptativa revelou-se a melhor das quatro configurações estudadas neste cenário, sobretudo em **frequência de soluções com fitness 1,0000**. A média da geração da primeira solução perfeita deve ser interpretada apenas entre as execuções bem-sucedidas: não permite concluir, por si só, que uma estratégia seja globalmente mais rápida.

**Limitações:** os resultados aplicam-se às sementes e ao adversário testados, não constituindo garantia de ótimo em todas as execuções ou noutros perfis. A fitness mantém os mesmos patamares; a melhoria atua sobre a **pesquisa evolutiva**, não sobre a **função de avaliação**.

## 5. Explicação da função de fitness (documentação V2)

A função `Fitness.calculate_fitness()`, definida em `genforge/fitness.py`, transforma o resultado de **um combate** numa pontuação numérica usada pelo algoritmo genético para comparar os heróis. 
**Esta fórmula já existia no algoritmo original e não foi alterada na V2**: a atualização ao código consiste exclusivamente numa *docstring* explicativa. 
As melhorias da versão 2 modificam a forma de procurar soluções, não a forma de as avaliar.

### 5.1. Dados recebidos e validações

A função recebe `hero_won` (se o herói venceu), `turns` (turnos decorridos), `hero_initial_hp` e `hero_remaining_hp` (vida inicial e final do herói), e `monster_initial_hp` e `monster_remaining_hp` (vida inicial e final do monstro). 
Antes de calcular a pontuação, verifica que o número de turnos é positivo, que a vida inicial de ambos é positiva e que a vida restante de cada um está entre zero e a respetiva vida inicial. Caso alguma destas condições falhe, lança `ValueError`.

### 5.2. Quando o herói perde

A pontuação depende **apenas da proporção de vida retirada ao monstro**:

```text
M = monster_remaining_hp / monster_initial_hp
fitness = 0.49 * (1 - M)
```

Se o monstro terminar com toda a vida, a fitness é `0.0000`. Se perder metade da vida, a fitness é `0.2450`. Assim, mesmo sem vencer, um herói que causar mais dano é considerado melhor. 
A pontuação de derrota fica entre `0` e `0.49`, pelo que nunca ultrapassa a pontuação de uma vitória válida.

### 5.3. Quando o herói vence

A pontuação combina a vitória, a rapidez e a vida que o herói conserva:

```text
T = turns
H = hero_remaining_hp / hero_initial_hp
fitness = 0.5 + (0.5 / T) - (0.5 * (1 - H)) / (T * (T + 1))
```

- **`0.5`:** pontuação base atribuída à vitória; separa vitórias de derrotas.
- **`0.5 / T`:** recompensa a rapidez: quanto menos turnos forem necessários, maior esta parcela.
- **`0.5 * (1 - H) / (T * (T + 1))`:** penalização pela proporção de vida perdida pelo herói; para o mesmo número de turnos, conservar mais vida aumenta a fitness.

Por exemplo, uma vitória em **um turno, sem perder vida**, recebe `1.0000`, o máximo possível. Uma vitória em **dois turnos, sem perder vida**, recebe `0.7500`. Uma vitória em dois turnos em que o herói conserva **metade da vida inicial** recebe aproximadamente `0.7083` (`0.75 - 0.25/6`). Estes exemplos mostram que uma vitória mais rápida é prioritária e que a vida restante distingue vitórias com igual duração.

### 5.4. Relação com os patamares observados na V2

O combate é determinístico para os mesmos atributos. Por isso, **genótipos diferentes podem produzir resultados de combate com a mesma duração e proporção de vida restante**, obtendo exatamente a mesma fitness. Isto explica por que motivo a diversidade de genes não implica necessariamente diversidade de pontuações e por que podem surgir patamares na evolução.

Os novos indicadores `Unique fitness (4dp)`, `Fitness SD` e `Most common fitness` ajudam a **observar** estes patamares. A mutação adaptativa procura ultrapassá-los através de alterações maiores aos atributos quando a melhor pontuação estagna. **Nenhum destes mecanismos altera `calculate_fitness()` nem atribui pontos adicionais artificialmente.**

**Resumo para apresentação ao professor:** a fitness recompensa primeiro a vitória, depois a rapidez e, entre vitórias com o mesmo número de turnos, a conservação da vida. Nas derrotas, recompensa o dano causado. A V2 mantém esta regra de avaliação e melhora apenas os mecanismos de pesquisa e diagnóstico.

## 6. Organização dos ficheiros na Versão 2

| Ficheiro | Responsabilidade |
| --- | --- |
| [`genforge/fitness.py`](genforge/fitness.py) | Função original `Fitness.calculate_fitness()`; adicionada uma *docstring* explicativa sobre os critérios de vitória/derrota, fórmulas e validações, sem alterar a lógica nem os resultados do cálculo. |
| [`genforge/fitness_diagnostics.py`](genforge/fitness_diagnostics.py) | Métricas observacionais da distribuição de fitness. |
| [`genforge/genetic_algorithm.py`](genforge/genetic_algorithm.py) | Algoritmo base e operadores opcionais de crossover/mutação com limite configurável. |
| [`genforge/adaptive_mutation.py`](genforge/adaptive_mutation.py) | Controlo dos limites 15/25/45 conforme a estagnação. |
| [`genforge/__main__.py`](genforge/__main__.py) | Argumentos de linha de comandos e registo dos diagnósticos. |
| [`genforge/benchmark_crossover.py`](genforge/benchmark_crossover.py) | Comparação reprodutível de original, crossover 60% e 80%. |
| [`genforge/benchmark_adaptive_mutation.py`](genforge/benchmark_adaptive_mutation.py) | Comparação das quatro estratégias com sementes emparelhadas. |
| [`tests/test_fitness_diagnostics.py`](tests/test_fitness_diagnostics.py) | Testes das métricas de fitness. |
| [`tests/test_crossover.py`](tests/test_crossover.py) | Testes do crossover e das restrições dos genótipos. |
| [`tests/test_benchmark_crossover.py`](tests/test_benchmark_crossover.py) | Testes da metodologia comparativa do crossover. |
| [`tests/test_adaptive_mutation.py`](tests/test_adaptive_mutation.py) | Testes do controlador e da mutação variável. |
| [`tests/test_benchmark_adaptive_mutation.py`](tests/test_benchmark_adaptive_mutation.py) | Testes do benchmark final e do orçamento de avaliações. |

### Documentação técnica detalhada

- [Diagnóstico da fitness](docs/fitness_diagnostics.md)
- [Crossover aritmético](docs/crossover.md)
- [Benchmark do crossover](docs/benchmark_crossover.md)
- [Mutação adaptativa](docs/adaptive_mutation.md)
- [Benchmark das quatro estratégias](docs/benchmark_adaptive_mutation.md)

**Documentação académica:** a memória explicativa original foi conservada; a memória complementar da V2 descreve os melhoramentos, a metodologia, os resultados e os comandos.