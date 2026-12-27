# GenForge

**Advanced Programming: complete academic project · V1 + V2 improvements**

GenForge uses a genetic algorithm to answer one question. **How should a hero spend 200 attribute points to defeat Gojira as quickly as possible?** Among heroes that win in the same number of turns, the algorithm favors the one that keeps the largest fraction of its starting HP.

Each run evaluates 30 heroes across 51 populations, from G00 to G50. That adds up to **1,530 simulated battles** against the same opponent.

> **Version note:** the following sections describe the **original** algorithm, which remains the default. Optional **V2** features and experiments are documented in the final section of this README.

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

# GenForge V2 — Evolution of the genetic algorithm

**Complementary version.** V2 retains the combat simulator and original algorithm as a reference, while adding diagnostic tools, optional arithmetic crossover, optional adaptive mutation and reproducible comparative benchmarks.
The combat classes, damage rules, classic opponent and fitness formula remain unchanged.

## 1. Objectives and changes

The original algorithm may converge on solutions with fitness below 1.0000, even when better solutions exist.
Furthermore, different genotypes may produce equivalent combat outcomes and receive the same score.
V2 was developed to **measure this behavior more effectively** and **experiment with alternative search strategies**, while preserving the original evaluation method.

| Stage | Change | Purpose |
| --- | --- | --- |
| **Phase 1** | Fitness distribution diagnostics | Tracks distinct fitness scores (to four decimal places), standard deviation, frequency of the most common score and victories, without influencing selection. |
| **Phase 2** | Optional arithmetic crossover | Combines attributes from two parents, preserving the 200-point total and minimum attribute values. |
| **Phase 3** | Crossover benchmark | Compares the original mode with 60% and 80% crossover, using the same seeds and battle budget. |
| **Phase 4** | Optional adaptive mutation | Increases the maximum point transfer when the best fitness stagnates. |
| **Phase 4B** | Final benchmark | Compares four strategies: original, 60% crossover, adaptive mutation and a combination of the two. |

**Compatibility:** `python -m genforge` retains the original mode, with tournament selection, two elites and mutation of up to 15 points.
V2 options must be explicitly enabled. The additional diagnostic information is purely observational.

## 2. How the improvements work

### 2.1. Fitness diagnostics

Two heroes may have different genes and win under equivalent conditions, receiving the same fitness score. For example, a one-turn victory without losing HP always scores **1.0000**. The diagnostics distinguish **genetic diversity** (distinct gene combinations) from **fitness diversity** (distinct scores). They do not change the formula or the criteria for selecting the best individuals.

The terminal displays `Unique fitness (4dp)`, `Fitness SD` and `Most common fitness`. The `Unique` metric (distinct genotypes) is no longer displayed in the terminal, but remains in the JSON file for analysis.

### 2.2. Arithmetic crossover

With `--crossover`, non-elite offspring can be generated from two parents. Crossover uses a weighted combination of attributes, with adjustments to ensure integer genes, a total of **200** points and minimum attribute values. Mutation is then applied as usual.

The `--crossover-rate` option specifies the probability of applying crossover to each offspring; its default value, when enabled, is **0.8**. The benchmarks separately examined rates of 60% and 80%. The operator may increase diversity, but does not guarantee higher fitness.

### 2.3. Adaptive mutation

Mutation still transfers points between **two attributes**, without creating or losing points. The difference is the **maximum transfer limit**, which depends on the number of consecutive generations without an improvement in the best fitness:

| Search state | Mutation limit |
| --- | ---: |
| Normal operation | 15 points |
| 5 consecutive generations without improvement | 25 points |
| 10 consecutive generations without improvement | 45 points |
| New improvement in best fitness | Returns to 15 points |
| Maximum fitness of 1.0000 reached | Remains at 15 points |

The maximum limit does not mean that each mutation transfers exactly that number of points. The transfer remains random and is limited by the points available in the donor attribute. When adaptive mutation is enabled, the terminal displays `Mutation max` and `Stagnation`.

**Important:** the values 15/25/45 and thresholds 5/10 are experimental choices for this version; they are not new combat rules.

## 3. Running the project in Windows Command Prompt (CMD)

Run all the following commands **from the project root**, which contains the `genforge/` directory.

### 3.1. Setup and tests

```cmd
python -m pip install -e ".[charts]"
python -m unittest discover -s tests -p "test_*.py" -v
```

The latest V2 validation in the Windows environment recorded **109 passing tests**, with no errors or failures. To run only the new test groups:

```cmd
python -m unittest discover -s tests -p "test_fitness_diagnostics.py" -v
python -m unittest discover -s tests -p "test_crossover.py" -v
python -m unittest discover -s tests -p "test_benchmark_crossover.py" -v
python -m unittest discover -s tests -p "test_adaptive_mutation.py" -v
python -m unittest discover -s tests -p "test_benchmark_adaptive_mutation.py" -v
```

### 3.2. Running each evolutionary configuration

**Original algorithm** (without optional operators):

```cmd
python -m genforge --seed 42
```

**60% arithmetic crossover:**

```cmd
python -m genforge --crossover --crossover-rate 0.6 --seed 42
```

**Adaptive mutation without crossover:**

```cmd
python -m genforge --adaptive-mutation --seed 42
```

**60% crossover combined with adaptive mutation:**

```cmd
python -m genforge --crossover --crossover-rate 0.6 --adaptive-mutation --seed 42
```

The `--seed 42` option allows the same experimental configuration to be reproduced. Without `--seed`, the search uses unfixed randomness. In all these runs, the standard execution history is written to `runs/genforge_experiment.json` **and replaces the previous file**.

To generate the three charts for the **latest standard run**:

```cmd
python -m genforge.results_visualizer
```

### 3.3. Crossover benchmark (Phase 3)

```cmd
python -m genforge.benchmark_crossover --seeds 100 --charts
```

Compares the original algorithm, 60% crossover and 80% crossover using 100 paired seeds. Results are saved in `runs/crossover_benchmark/`, without modifying the standard run's JSON file.

### 3.4. Four-strategy benchmark (Phase 4B)

Quick test with 5 seeds:

```cmd
python -m genforge.benchmark_adaptive_mutation --seeds 5
```

**First sample:** seeds 0 to 99:

```cmd
python -m genforge.benchmark_adaptive_mutation --seeds 100 --charts --output runs/adaptive_mutation_benchmark_000_099
```

**Second control sample:** seeds 100 to 199:

```cmd
python -m genforge.benchmark_adaptive_mutation --start-seed 100 --seeds 100 --charts --output runs/adaptive_mutation_benchmark_100_199
```

Each sample compares four strategies. Results are saved in separate directories, containing `summary.json`, `per_run.csv`, `evolution.csv` and the charts `mean_best_fitness.png`, `perfect_runs.png` and `fitness_diversity.png` (when using `--charts`). Chart generation requires the optional `.[charts]` dependency.

### 3.5. Interpreting benchmark output in CMD

The Phase 4B benchmark prints one summary line for each of the four strategies, followed by three paired comparisons with the original algorithm.
For example, the quick test with **5 seeds (0 to 4)** produced the following actual output:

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

This example was generated using the following command:

```cmd
python -m genforge.benchmark_adaptive_mutation --seeds 5 --charts --output runs/benchmark_validacao_final
```

**Meaning of the output fields:**

- **`original`, `crossover_60`, `adaptive_mutation`, `crossover_60_adaptive`:** identify the original algorithm, 60% crossover, adaptive mutation alone and the combination of crossover and adaptive mutation, respectively.
- **`Mean best`:** mean best fitness obtained in the final generation of each run for that strategy. The closer it is to `1.0000`, the better the average final result.
- **`Perfect`:** number of runs that achieved fitness `1.0000`, relative to the total number of seeds tested. For example, `5/5` means five perfect runs across five seeds.
- **`Mean perfect G (successes)`:** mean first generation in which fitness `1.0000` was achieved, **among successful runs only**. For example, `20.6` means that, in successful runs, the first perfect solution appeared at generation 20.6 on average. It does not measure the duration of unsuccessful runs.
- **`Paired Δ fitness`:** mean difference in final best fitness compared with the original algorithm, calculated using the **same seeds**. A positive value favors the compared strategy; `+0.0000` indicates no mean difference at the displayed precision.
- **`Better/equal/worse`:** number of seeds for which the compared strategy ended with higher, equal or lower fitness than the original. For example, `4/1/0` represents four better results, one equal result and no worse results.
- **`Benchmark files exported to`:** directory containing the benchmark files and charts. It is separate from the standard run's JSON file (`runs/genforge_experiment.json`).

**Interpreting this example:** with five seeds, adaptive mutation alone and the combined strategy achieved maximum fitness in every run (`5/5`), while the original algorithm and crossover alone achieved it in `1/5` runs. Although both adaptive strategies recorded `Mean best: 1.0000`, this does not mean they found the perfect solution in the same generation. The `Mean perfect G` values show that difference among successful runs.

**Methodological note:** five seeds are suitable for a quick functional check, but **do not replace the main 200-seed benchmark** described in the next section.
Success rates and averages may vary depending on sample size and the selected seeds.

## 4. Consolidated experimental results

Two independent samples of **100 seeds each** were tested against the **classic Gojira** `[75, 60, 40, 25]`. Each strategy used 51 populations of 30 individuals, amounting to **1,530 battles per run**. The full experiment comprised **800 runs and 1,224,000 battles**.

| Strategy | Mean best fitness¹ | Perfect runs / 200 | Success rate |
| --- | ---: | ---: | ---: |
| Original | ≈ 0.8425 | 84/200 | 42% |
| 60% crossover | ≈ 0.8071 | 58/200 | 29% |
| **Adaptive mutation** | **≈ 0.9990** | **199/200** | **99.5%** |
| 60% crossover + adaptive mutation | ≈ 0.9978 | 198/200 | 99% |

¹ Consolidated means calculated from the rounded averages displayed in the terminal for each 100-seed sample.

In the **paired** comparison of the 200 seeds, adaptive mutation alone finished with a better result than the original algorithm for **116** seeds, tied for **84**, and recorded no worse results among the observed seeds.

**Interpretation:** crossover alone increased the diversity observed in earlier experiments, but did not consistently improve fitness. Adaptive mutation proved to be the best of the four configurations studied in this scenario, particularly in the **frequency of solutions with fitness 1.0000**. The mean generation in which the first perfect solution appears must be interpreted only among successful runs: by itself, it does not establish that one strategy is faster overall.

**Limitations:** the results apply to the tested seeds and opponent and do not guarantee an optimal solution in every run or against other opponent profiles. The fitness plateaus remain unchanged; the improvement affects the **evolutionary search**, not the **evaluation function**.

## 5. Explanation of the fitness function (V2 documentation)

The `Fitness.calculate_fitness()` function, defined in `genforge/fitness.py`, converts the outcome of **one battle** into a numerical score used by the genetic algorithm to compare heroes.
**This formula already existed in the original algorithm and was not changed in V2**: the code update consists solely of an explanatory docstring.
The V2 improvements change how solutions are searched for, not how they are evaluated.

### 5.1. Inputs and validation

The function accepts `hero_won` (whether the hero won), `turns` (turns played), `hero_initial_hp` and `hero_remaining_hp` (the hero's initial and final HP), and `monster_initial_hp` and `monster_remaining_hp` (the monster's initial and final HP).
Before calculating the score, it verifies that the number of turns is positive, that both characters' initial HP is positive, and that each character's remaining HP is between zero and their respective initial HP. If any of these conditions fails, it raises `ValueError`.

### 5.2. When the hero loses

The score depends **solely on the fraction of HP removed from the monster**:

```text
M = monster_remaining_hp / monster_initial_hp
fitness = 0.49 * (1 - M)
```

If the monster finishes with full HP, the fitness score is `0.0000`. If it loses half its HP, the fitness score is `0.2450`. Thus, even without winning, a hero that deals more damage is considered better.
The defeat score ranges from `0` to `0.49`, so it never exceeds the score of a valid victory.

### 5.3. When the hero wins

The score combines victory, speed and the HP the hero retains:

```text
T = turns
H = hero_remaining_hp / hero_initial_hp
fitness = 0.5 + (0.5 / T) - (0.5 * (1 - H)) / (T * (T + 1))
```

- **`0.5`:** base score awarded for a victory; separates victories from defeats.
- **`0.5 / T`:** rewards speed: the fewer turns required, the larger this component.
- **`0.5 * (1 - H) / (T * (T + 1))`:** penalty for the fraction of HP lost by the hero; for the same number of turns, retaining more HP increases fitness.

For example, a **one-turn victory without losing HP** scores `1.0000`, the maximum possible value. A **two-turn victory without losing HP** scores `0.7500`. A two-turn victory in which the hero retains **half of its initial HP** scores approximately `0.7083` (`0.75 - 0.25/6`). These examples show that faster victories take priority and that remaining HP distinguishes victories of equal duration.

### 5.4. Relationship to the plateaus observed in V2

Combat is deterministic for the same attributes. Therefore, **different genotypes may produce combat outcomes with the same duration and fraction of remaining HP**, resulting in identical fitness scores. This explains why genetic diversity does not necessarily imply score diversity and why evolutionary plateaus may occur.

The new indicators `Unique fitness (4dp)`, `Fitness SD` and `Most common fitness` help **observe** these plateaus. Adaptive mutation seeks to overcome them by making larger attribute changes when the best score stagnates. **None of these mechanisms changes `calculate_fitness()` or artificially awards additional points.**

**Summary for academic presentation:** fitness rewards victory first, then speed, and, among victories with the same number of turns, HP retention. In defeats, it rewards damage dealt. V2 retains this evaluation rule and improves only the search and diagnostic mechanisms.

## 6. Source files in V2

| File | Responsibility |
| --- | --- |
| [`genforge/fitness.py`](genforge/fitness.py) | Original `Fitness.calculate_fitness()` function; an explanatory docstring was added covering victory and defeat criteria, formulas and validation, without changing calculation logic or results. |
| [`genforge/fitness_diagnostics.py`](genforge/fitness_diagnostics.py) | Observational fitness distribution metrics. |
| [`genforge/genetic_algorithm.py`](genforge/genetic_algorithm.py) | Baseline algorithm and optional crossover and mutation operators with configurable limits. |
| [`genforge/adaptive_mutation.py`](genforge/adaptive_mutation.py) | Control of the 15/25/45 mutation limits according to stagnation. |
| [`genforge/__main__.py`](genforge/__main__.py) | Command-line arguments and diagnostic reporting. |
| [`genforge/benchmark_crossover.py`](genforge/benchmark_crossover.py) | Reproducible comparison of the original algorithm and 60% and 80% crossover. |
| [`genforge/benchmark_adaptive_mutation.py`](genforge/benchmark_adaptive_mutation.py) | Comparison of the four strategies using paired seeds. |
| [`tests/test_fitness_diagnostics.py`](tests/test_fitness_diagnostics.py) | Tests for fitness metrics. |
| [`tests/test_crossover.py`](tests/test_crossover.py) | Tests for crossover and genotype constraints. |
| [`tests/test_benchmark_crossover.py`](tests/test_benchmark_crossover.py) | Tests for the crossover comparison methodology. |
| [`tests/test_adaptive_mutation.py`](tests/test_adaptive_mutation.py) | Tests for the controller and variable mutation. |
| [`tests/test_benchmark_adaptive_mutation.py`](tests/test_benchmark_adaptive_mutation.py) | Tests for the final benchmark and evaluation budget. |

### Detailed technical documentation

- [Fitness diagnostics](docs/fitness_diagnostics.md)
- [Arithmetic crossover](docs/crossover.md)
- [Crossover benchmark](docs/benchmark_crossover.md)
- [Adaptive mutation](docs/adaptive_mutation.md)
- [Four-strategy benchmark](docs/benchmark_adaptive_mutation.md)

**Academic documentation:** the original explanatory report has been preserved; the complementary V2 report describes the improvements, methodology, results and commands.
