import math
import random
from copy import deepcopy
from datetime import timedelta, time
from .individual import Individual
from .proposal import Proposal
from katmlutils.utils import get_global_vars, update_global_vars
from timeit import default_timer as timer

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
        self.population: list[Individual] = []

        # initialize population
        if initial_individuals is not None:
            self.population = list(initial_individuals)  # defensive copy

        # fill if not enough
        while len(self.population) < num_of_individuals:
            self.population.append(Individual())
            
    # TODO: Experiment 2 two individuals GA beats multi individuals in 1 gen mutation
    def run(self, verbose: bool = True):
        total_time = 0
        best_ind = Individual()

        for gen in range(self.num_of_generations):
            start_time = timer()

            old_ind = deepcopy(best_ind)
            old_fitness = best_ind.compute_fitness()

            # ---- Early stopping ----
            if round(old_fitness, 4) >= 1.0:
                if verbose:
                    print("🎯 Perfect fitness achieved — stopping.")
                break

            # ---- Mutation ----
            best_ind.mutation()
            new_fitness = best_ind.compute_fitness()

            if new_fitness < old_fitness:
                best_ind = old_ind  # revert

            best_fitness = best_ind.compute_fitness()

            # ---- Logging ----
            gen_time = timer() - start_time
            total_time += gen_time

            if verbose:
                print(
                    f"[Gen {gen:4d}] "
                    f"Best: {best_fitness:.4f} | "
                    f"Sched: ({best_ind.total_num_of_scheduled_proposals}-{best_ind.total_num_of_clashes})/{best_ind.total_num_of_proposals} | "
                    f"NonClash: {best_ind.total_scheduled_non_clash_time}/{best_ind.total_proposals_duration_time} | "
                    f"Time: {gen_time:.4f}s"
                )

        print(
            f"[INFO] Best: {best_fitness:.4f} | "
            f"Sched: {best_ind.total_num_of_scheduled_proposals-best_ind.total_num_of_clashes}/{best_ind.total_num_of_proposals} | "
            f"Time: {total_time:.4f}s"
        )

        return best_ind

    # TODO: Experiment why 2 individuals GA beats multi individuals in 1 gen mutation
    def run_prev(self, verbose: bool = True):
        mutation_rate: float = 0.1
        crossover_rate: float = 0.25
        total_time: int = 0
        for gen in range(self.num_of_generations):
            start_time = timer()
            # ---- Compute fitness for each individual ----
            fitness_population = [(ind.compute_fitness(), ind) for ind in self.population]
            fitness_population.sort(key=lambda x: x[0], reverse=True)

            self.population = [ind for _, ind in fitness_population]

            best_fitness = fitness_population[0][0]
            best_ind = self.population[0]

            # ---- Early stopping ----
            if round(best_fitness, 4) >= 1.0:
                if verbose:
                    print("🎯 Perfect fitness achieved — stopping.")
                break

            # ---- Elitism ----
            top_pool = self.population[: self.num_of_individuals // 2]
            self.population[1] = deepcopy(best_ind)
            self.population[1].mutation()
            for i in range(int(self.num_of_individuals * crossover_rate), self.num_of_individuals):
                parent1 = random.choice(top_pool)
                parent2 = random.choice(top_pool)

                child_schedules = parent1.crossover(parent2.schedules)
                child = Individual(schedules=child_schedules)
                child.mutation(mutation_rate)

                self.population[i] = child

            # ---- Logging ----
            gen_time: float = timer() - start_time
            total_time += gen_time
            if verbose:
                print(
                    f"[Gen {gen:4d}] "
                    f"Best: {best_fitness:.4f} | "
                    f"Sched: ({best_ind.total_num_of_scheduled_proposals}-{best_ind.total_num_of_clashes})/{best_ind.total_num_of_proposals} | "
                    f"NonClash: {best_ind.total_scheduled_non_clash_time}/{best_ind.total_proposals_duration_time} | "
                    f"Mut: {mutation_rate:.4f} | "
                    f"Cross: {crossover_rate:.4f} | "
                    f"Time: {gen_time:.4f}s"
                )

        print(
            f"[INFO] Best: {best_fitness:.4f} | "
            f"Sched: {best_ind.total_num_of_scheduled_proposals-best_ind.total_num_of_clashes}/{best_ind.total_num_of_proposals} | "
            f"Time: {total_time:.4f}s"
        )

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

def full_timetable(num_of_individuals: int=10, num_of_generations: int=5000, initial_individuals: list[Individual]=[]) -> list[Proposal]:
    ga = Genetic_Algorithm(num_of_individuals=num_of_individuals, num_of_generations=num_of_generations, initial_individuals=initial_individuals)
    return ga.run().schedules

def total_hours(time: time) -> float:
    return timedelta(hours=time.hour, minutes=time.minute, seconds=time.second).total_seconds() / (60 * 60)

def daily_timetables_combined(
    num_of_individuals: int = 10,
    num_of_generations: int = 1000
) -> list[Proposal]:

    START_DATE, END_DATE, proposals_dict, MAINTENANCE_ON = get_global_vars()
    PROPOSALS = [Proposal.from_dict(p) for p in proposals_dict]

    # -------------------------------------------------
    # 1) BUILD HOURLY LST FEASIBILITY DISTRIBUTION
    # -------------------------------------------------
    hourly_proposals_distribution = {h: [] for h in range(24)}

    for i, p in enumerate(PROPOSALS):
        start_hour = total_hours(p.lst_start_time)
        end_hour = total_hours(p.lst_start_end_time)

        for h in range(24):
            bucket_start = h
            bucket_end = h + 1

            if start_hour < end_hour:
                # normal window
                if bucket_start < end_hour and bucket_end > start_hour:
                    hourly_proposals_distribution[h].append(i)
            else:
                # wrap-around window
                if bucket_start < end_hour or bucket_end > start_hour:
                    hourly_proposals_distribution[h].append(i)

    # -------------------------------------------------
    # 2) DAY-BY-DAY SELECTION + DAILY GA
    # -------------------------------------------------
    scheduled_idxs: set[int] = set()

    num_days = (END_DATE - START_DATE).days + 1

    for d in range(num_days):
        day_start = START_DATE + timedelta(days=d)
        day_end = day_start + timedelta(days=1)

        daily_idxs: list[int] = []

        h = 0
        while h < 24:
            candidate_idxs = (
                set(hourly_proposals_distribution[h])
                - scheduled_idxs
                - set(daily_idxs)
            )

            if not candidate_idxs:
                h += 1
                continue

            tried_idxs: set[int] = set()
            selected_idx: int | None = None

            while candidate_idxs - tried_idxs:
                idx = random.choice(list(candidate_idxs - tried_idxs))
                tried_idxs.add(idx)

                p: Proposal = PROPOSALS[idx]

                # ---- check if proposal can be scheduled at all on this day
                can_be_scheduled = False
                for start_dt, end_dt in p.get_utc_windows(day_start):
                    if (
                        p.all_constraints_met(start_dt)
                        or p.all_constraints_met(end_dt)
                    ):
                        can_be_scheduled = True
                        break

                if can_be_scheduled:
                    selected_idx = idx
                    break

            if selected_idx is None:
                h += 1
                continue

            daily_idxs.append(selected_idx)

            # duration-aware shift
            dur_hours = max(
                1,
                math.ceil(PROPOSALS[selected_idx].simulated_duration / 3600)
            )
            h += 1

        print(f"[DAY {d}] picked {len(daily_idxs)} candidates")

        if not daily_idxs:
            continue

        # -------------------------------------------------
        # 3) DAILY GA (LOCAL OPTIMIZATION)
        # -------------------------------------------------
        daily_proposals = [PROPOSALS[idx] for idx in daily_idxs]

        update_global_vars(
            start_date=day_start,
            end_date=day_end,
            maintenance_on=MAINTENANCE_ON,
            proposals=[p.to_dict() for p in daily_proposals]
        )

        ga = Genetic_Algorithm(
            num_of_individuals=5,
            num_of_generations=100,
            initial_individuals=[]
        )

        best_daily_ind = ga.run()
        best_daily_ind.clean_up_for_frontend(maintenance_on=MAINTENANCE_ON)
        best_daily = best_daily_ind.schedules

        best_by_id = {p.id: p for p in best_daily}

        # ONLY non-clashing scheduled proposals
        for idx in daily_idxs:
            pid = PROPOSALS[idx].id

            if pid not in best_by_id:
                continue

            scheduled_dt = best_by_id[pid].scheduled_start_datetime

            if scheduled_dt is not None and pid not in best_daily_ind.clash_ids:
                PROPOSALS[idx].scheduled_start_datetime = scheduled_dt
                scheduled_idxs.add(idx)
            else:
                # critical: keep reusable for future days
                PROPOSALS[idx].scheduled_start_datetime = None

    # -------------------------------------------------
    # 4) FINAL GA (GLOBAL CLEANUP)
    # -------------------------------------------------
    update_global_vars(
        start_date=START_DATE,
        end_date=END_DATE,
        maintenance_on=MAINTENANCE_ON,
        proposals=[p.to_dict() for p in PROPOSALS]
    )

    ga_final = Genetic_Algorithm(
        num_of_individuals=num_of_individuals,
        num_of_generations=num_of_generations,
        initial_individuals=[Individual(schedules=PROPOSALS)]
    )

    final_individual = ga_final.run()
    final_individual.clean_up_for_frontend(maintenance_on=MAINTENANCE_ON)
    final_schedule = final_individual.schedules

    # restore globals (important for caller)
    update_global_vars(
        start_date=START_DATE,
        end_date=END_DATE,
        maintenance_on=MAINTENANCE_ON,
        proposals=[p.to_dict() for p in PROPOSALS]
    )

    return final_schedule

def main():
    START_DATE, END_DATE, proposals_dict, MAINTENANCE_ON = get_global_vars()

    PROPOSALS = [Proposal.from_dict(p) for p in proposals_dict]
    initial_individuals: list[Individual] = []

    scheduled_proposals = full_timetable(num_of_individuals=10, num_of_generations=10000, initial_individuals=initial_individuals)
    #scheduled_proposals = daily_timetables_combined(num_of_individuals=10, num_of_generations=500)

if __name__ == "__main__":
    main()
