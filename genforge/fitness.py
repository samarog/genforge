class Fitness:

    def calculate_fitness(
        self,
        hero_won: bool,
        turns: int,
        hero_initial_hp: int,
        hero_remaining_hp: int,
        monster_initial_hp: int,
        monster_remaining_hp: int
    ) -> float:

        """Score a battle without changing its outcome or the fitness rules.

        Defeat: 0.49 * (1 - monster_remaining_hp / monster_initial_hp).
        Victory: 0.5 + 0.5 / turns
                 - 0.5 * (1 - hero_remaining_hp / hero_initial_hp)
                   / (turns * (turns + 1)).

        Defeats score at most 0.49; victories score above 0.5.
        Faster wins rank higher, and remaining hero HP breaks ties in turns.
        A one-turn victory with full HP scores 1.0. Invalid battle data
        raises ValueError before scoring.
        """

        # Validate input
        if turns <= 0:
            raise ValueError("Turns must be greater than zero.")

        if hero_initial_hp <= 0 or monster_initial_hp <= 0:
            raise ValueError("Initial HP must be greater than zero.")

        if not 0 <= hero_remaining_hp <= hero_initial_hp:
            raise ValueError("Invalid hero remaining HP.")

        if not 0 <= monster_remaining_hp <= monster_initial_hp:
            raise ValueError("Invalid monster remaining HP.")

        # if defeat: fitness between 0 and 0.49
        if not hero_won:
            damage_ratio = 1 - (monster_remaining_hp / monster_initial_hp)
            return 0.49 * damage_ratio

        # if victory: fitness based on turns and remaining HP
        hp_ratio = hero_remaining_hp / hero_initial_hp

        fitness = (
                0.5                         # Base score for winning the battle
                + (0.5 / turns)             # Reward faster victories (fewer turns = higher fitness)
                - (0.5 * (1 - hp_ratio))    # Calculate the penalty based on HP lost
                / (turns * (turns + 1))     # Reduce the HP penalty according to battle duration
        )

        return fitness