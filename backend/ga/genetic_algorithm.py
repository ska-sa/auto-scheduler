import random
from .individual import Individual

class Genetic_Algorithm:
    """
    Implements a Genetic_Algorithm to optimize the scheduling of a set of proposals.
    """
    def __init__(
        self,
        initial_individuals: list[Individual] = None,
        num_of_individuals: int = 20,
        num_of_generations: int = 1000,
    ) -> None:
        """
        Initializes the Genetic_Algorithm with the given parameters.

        Args:
            initial_individuals (list[Individual], optional): A list of initial Individuals to start the genetic algorithm.
            num_of_individuals (int, optional): The number of Individuals in the population. Defaults to 10.
            num_of_generations (int, optional): The number of generations to evolve the population. Defaults to 1000.

        Returns:
            None
        """

        self.num_of_individuals = num_of_individuals
        self.num_of_generations = num_of_generations

        # initialize population
        self.population: list[Individual] = (
            initial_individuals if initial_individuals else []
        )

        # fill if not enough
        while len(self.population) < num_of_individuals:
            self.population.append(Individual())

        # Run the GA main loop
        self.run(True)

    def run(self, verbose: bool = True):
        prev_fitness = 0.0

        for gen in range(self.num_of_generations):

            # ---- Compute fitness for each individual ----
            fitness_population = [(ind.compute_fitness(), ind) for ind in self.population]
            fitness_population.sort(key=lambda x: x[0], reverse=True)

            self.population = [ind for _, ind in fitness_population]

            best_fitness = fitness_population[0][0]
            best_ind = self.population[0]
            avg_fitness = sum(f for f, _ in fitness_population) / self.num_of_individuals

            # ---- Diversity estimation ----
            unique_fitness_count = len(set(round(f, 4) for f, _ in fitness_population))
            diversity_ratio = unique_fitness_count / self.num_of_individuals

            # ---- Adaptive mutation ----
            if diversity_ratio < 0.5 or prev_fitness == best_fitness:
                boost = 0.25
            else:
                boost = 0.0

            mutation_rate = random.uniform(0.2, 0.4 + boost)
            crossover_rate = random.uniform(0.3, 0.6 + boost)

            prev_fitness = best_fitness

            # ---- Logging ----
            if verbose:
                print(
                    f"[Gen {gen:4d}] "
                    f"Best: {best_fitness:.5f} | "
                    f"Sched: {best_ind.total_num_of_scheduled_proposals}/{best_ind.total_num_of_proposals} | "
                    f"NonClash: {best_ind.total_scheduled_non_clash_time}/{best_ind.total_proposals_duration_time} | "
                    f"Avg: {avg_fitness:.3f} | "
                    f"Div: {diversity_ratio:.2f} | "
                    f"Mut: {mutation_rate:.2f}"
                )

            # ---- Early stopping ----
            if round(best_fitness, 4) >= 1.0:
                if verbose:
                    print("🎯 Perfect fitness achieved — stopping.")
                break

            # ---- Elitism ----
            num_elites = max(2, int(self.num_of_individuals * crossover_rate))
            elites = self.population[:num_elites]

            # ---- Reproduction ----
            new_population = elites.copy()
            top_pool = self.population[: self.num_of_individuals // 2]

            while len(new_population) < self.num_of_individuals:
                parent1 = random.choice(top_pool)
                parent2 = random.choice(top_pool)

                child_schedules = parent1.crossover(parent2.schedules)
                child = Individual(schedules=child_schedules)
                child.mutation(mutation_rate)

                new_population.append(child)

            # ---- Dedup using schedule signature ----
            unique = {}
            for ind in new_population:
                sig = tuple(
                    (p.proposal_id, p.scheduled_start_datetime)
                    for p in sorted(ind.schedules, key=lambda x: x.proposal_id)
                )
                unique[sig] = ind

            self.population = list(unique.values())

            # ---- Refill if removed too many duplicates ----
            while len(self.population) < self.num_of_individuals:
                self.population.append(Individual())

        return self.get_best_fit_individual()

    def get_best_fit_individual(self) -> Individual:
        """
        Retrieves the Individual with the highest fitness score from the current population.

        Args:
            None

        Returns:
            Individual: The Individual with the highest fitness score in the current population.
        """
        return max(self.population, key=lambda ind: ind.compute_fitness())