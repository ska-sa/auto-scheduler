import math
import random
from copy import deepcopy
from matplotlib import pyplot as plt
from timeit import default_timer as timer
from datetime import date, datetime, timedelta, time

from ..models.proposal import Proposal
from ..utils.astronomy import (
    get_global_vars,
    update_global_vars,
    get_plane_arrival_and_departure_blocks,
    BUILD_DURATION,
)

START_DATE: date = date.today()
END_DATE: date = date.today()
MAINTENANCE_ON: bool = False
PROPOSALS: list[Proposal] = []


def generate_random_start_datetime(proposal: Proposal) -> datetime | None:
    """
    Generates a random start datetime for a proposal, ensuring that all constraints are met.

    Args:
        proposal (Proposal): The proposal object for which to generate a random start datetime.

    Returns:
        datetime|None: A randomly generated start datetime that meets all constraints, or None if no valid datetime could be found.
    """
    total_days: int = (END_DATE - START_DATE).days + 1

    # Cap number of days to try to 3
    num_dates_to_try: int = int(min(3, total_days))

    # Generate unique random dates
    all_dates = [START_DATE + timedelta(days=i) for i in range(total_days)]
    random_dates = random.sample(all_dates, k=num_dates_to_try)

    for observation_date in random_dates:
        # Get LST windows for the proposal on the selected observation date
        lst_windows: list[tuple[datetime, datetime]] = proposal.get_utc_windows(
            observation_date
        )

        random.shuffle(lst_windows)

        for lst_window_start_utc, lst_window_end_utc in lst_windows:
            available_window_minutes = (
                int((lst_window_end_utc - lst_window_start_utc).total_seconds()) // 60
            )
            offset_minutes: int = random.randint(0, available_window_minutes)
            candidate_start_datetime: datetime = lst_window_start_utc + timedelta(
                minutes=offset_minutes
            )
            candidate_end_datetime: datetime = candidate_start_datetime + timedelta(
                seconds=proposal.simulated_duration
            )
            if (
                proposal.all_constraints_met(candidate_start_datetime, MAINTENANCE_ON)
                and candidate_end_datetime.date() <= END_DATE
            ):
                return candidate_start_datetime
    return None


class Individual:
    """
    An Individual represents a candidate solution in an optimization problem, typically in the context of evolutionary algorithms.
    """

    def __init__(self, schedules: list[Proposal] | None = None):
        """
        Initialize an Individual object.

        Args:
            schedules (list[Schedule], optional): A list of Schedule objects associated with the Individual. If not provided, the `generate()` method will be called to generate the schedules.

        Returns:
            None
        """
        global START_DATE, END_DATE, PROPOSALS, MAINTENANCE_ON
        START_DATE, END_DATE, proposals_dict, MAINTENANCE_ON = get_global_vars()
        PROPOSALS = [Proposal.from_dict(p) for p in proposals_dict]
        self.schedules: list[Proposal] = []

        if schedules is None:
            self.generate()
        else:
            self.schedules = schedules

        # Metrics related attributs
        self.total_num_of_proposals: int = len(self.schedules)
        self.total_num_of_scheduled_proposals: int = 0
        self.total_scheduled_non_clash_time: int = 0
        self.total_proposals_duration_time: int = 0
        self.total_num_of_clashes: int = 0
        self.clash_ids: set[int] = set()
        self.clash_idxs: set[int] = set()
        self.unscheduled_idxs: set[int] = set()

        # Keep track of id to idx mapping
        self.id_to_idx: dict[int, int] = {
            p.id: idx for idx, p in enumerate(self.schedules)
        }

    def generate(self) -> None:
        """
        Generate schedules from proposals for an Individual.

        Args:
            None

        Returns:
            None
        """
        global PROPOSALS
        for proposal in PROPOSALS:
            schedule_proposal: Proposal = deepcopy(proposal)  # Creating a copy
            schedule_proposal.scheduled_start_datetime = None

            self.schedules.append(schedule_proposal)
        return

    def compute_fitness(self) -> float:
        """
        Compute the fitness for the individual's schedule, which is computed by total_correctly_scheduled_time / total_proposals_duration.

        Args:
            None

        Returns:
            float: Fitness in range [0, 1]
        """
        # Reset Individual's metrics
        self.total_num_of_scheduled_proposals = 0
        self.total_scheduled_non_clash_time = 0
        self.total_proposals_duration_time = 0
        self.total_num_of_clashes = 0
        self.clash_ids.clear()
        self.clash_idxs.clear()
        self.unscheduled_idxs.clear()

        # Build-aware start and end times
        starts: list[datetime] = []
        ends: list[datetime] = []

        # Keeping track of previous build info
        latest_resources_list: list[str] = list()
        latest_pool_list: list[str] = list()

        # Sorting the schedules  and making a copy as to avoid mutating the original schedule list
        proposals = sorted(
            self.schedules, key=lambda p: p.scheduled_start_datetime or datetime.max
        )
        scheduled: list[Proposal] = [
            p for p in proposals if p.scheduled_start_datetime is not None
        ]
        total_scheduled: int = 0

        for p in scheduled:
            build_time = 0

            p_resources, p_pools = p.get_build_info()

            if (
                not latest_resources_list
                or not latest_pool_list
                or not set(p_resources).issubset(latest_resources_list)
                or not set(p_pools).issubset(latest_pool_list)
            ):
                build_time = BUILD_DURATION
                latest_resources_list = p_resources
                latest_pool_list = p_pools

            p.build_time = build_time

            start_with_build = p.scheduled_start_datetime - timedelta(
                seconds=build_time
            )
            end = p.scheduled_start_datetime + timedelta(seconds=p.simulated_duration)

            starts.append(start_with_build)
            ends.append(end)

            # Total scheduled durations
            total_scheduled += p.simulated_duration + build_time

        # Update count of the number of scheduled proposals
        self.total_num_of_scheduled_proposals = len(scheduled)

        # Reset total proposals duration time to total duration for UNSCHEDULED proposals
        self.total_proposals_duration_time = total_scheduled + sum(
            p.simulated_duration if p.scheduled_start_datetime is None else 0
            for p in self.schedules
        )
        if not scheduled:
            return 0.0

        # Compute total clash time
        total_clash: int = 0
        n = self.total_num_of_scheduled_proposals

        for i in range(n):
            for j in range(i + 1, n):
                latest_start: datetime = max(starts[i], starts[j])
                earliest_end: datetime = min(ends[i], ends[j])

                overlap: int = (earliest_end - latest_start).total_seconds()
                if overlap > 0:
                    total_clash += overlap
                    for k in [i, j]:  # Add both proposals to clash context
                        clash_id: int = scheduled[k].id
                        clash_idx: int = self.id_to_idx[clash_id]
                        self.clash_ids.add(clash_id)
                        self.clash_idxs.add(clash_idx)
                elif starts[j] >= ends[i]:
                    break

        # Update num of clashes
        self.total_num_of_clashes = len(self.clash_idxs)

        # Update unscheduled list
        for idx, p in enumerate(self.schedules):
            if p.scheduled_start_datetime is None:
                self.unscheduled_idxs.add(idx)

        # Non-clashing scheduled time
        self.total_scheduled_non_clash_time = int(total_scheduled - total_clash)

        # Fitnes (Time biased) 227/254 Gives high priority to longer proposals.
        # fitness: float = (self.total_scheduled_non_clash_time / self.total_proposals_duration_time)

        # Fitness (Clash Strict 1) 230/254
        # fitness: float = (self.total_num_of_scheduled_proposals - self.total_num_of_clashes) / self.total_num_of_proposals

        # Fitness (Clash Strict 2) 227/224. Aim of this fitness function is to minimize number of unscheduled and clashing proposals*
        fitness: float = 1 / (
            1
            + self.total_num_of_proposals
            - self.total_num_of_scheduled_proposals
            + self.total_num_of_clashes
        )

        # Fitness (Balanced Time and Clash) 224/254
        # fitness: float = (self.total_scheduled_non_clash_time / self.total_proposals_duration_time) * ((self.total_num_of_proposals - self.total_num_of_clashes) / (self.total_num_of_proposals))

        return fitness

    def crossover(self, schedules: list[Proposal]) -> list[Proposal]:
        """
        Perform crossover between the schedules of the current Individual and the provided schedules.

        Args:
            schedules (list[Proposa]): The schedules of another Individual to be used in the crossover operation.

        Returns:
            list[Proposal]: The offspring's schedules resulting from the crossover operation.
        """
        offspring_schedules: list[Proposal] = []
        for schedule1, schedule2 in zip(self.schedules, schedules):
            # Pick s randomly from either s1 or s2
            schedule = schedule1 if random.random() > 0.5 else schedule2
            offspring_schedules.append(deepcopy(schedule))  # Creating a copy
        return offspring_schedules

    def mutation(self, mutation_rate: float = 0.3) -> None:
        """
        Perform mutation on the schedules of the Individual.

        Args:
            mutation_rate (float, optional): The rate of mutation, ranging from 0.0 to 1.0. Defaults to 0.3.

        Returns:
            None
        """
        n: int = len(self.schedules)
        if n == 0:  # Exit if individual has no schedules
            return
        num_mutations: int = 1
        indexes: list[int] = random.sample(range(n), num_mutations)

        if self.clash_idxs:
            indexes.append(random.choice(seq=list(self.clash_idxs)))
        if self.unscheduled_idxs:
            indexes.append(random.choice(seq=list(self.unscheduled_idxs)))
        for idx in set(indexes):
            p = self.schedules[idx]
            p.scheduled_start_datetime = (
                generate_random_start_datetime(p) if random.random() > 0.1 else None
            )
        return

    def remove_clashes(self) -> None:
        """Remove clashes from the schedules of the Individual by setting the scheduled_start_datetime of clashing proposals to None.

        Args:
            None
        """
        for idx in self.clash_idxs:
            self.schedules[idx].scheduled_start_datetime = None
        return

    def add_build_time_after_maintenance(self) -> None:
        """Makes sure that every observation that follows straight after a maintenance period has a build block."""

        # Sorting the schedules  and making a copy as to avoid mutating the original schedule list
        proposals = sorted(
            self.schedules, key=lambda p: p.scheduled_start_datetime or datetime.max
        )
        scheduled: list[Proposal] = [
            p for p in proposals if p.scheduled_start_datetime is not None
        ]

        last_maintenance_time: datetime = datetime.combine(START_DATE, time())
        last_checked_date: date = START_DATE - timedelta(days=1)
        built_after_last_maintenance: bool = (
            False  # Whether another observation has been scheduled since the last maintenance period
        )

        for p in scheduled:

            num_days_to_check = (
                p.scheduled_start_datetime.date() - last_checked_date
            ).days
            for d in [
                last_checked_date + timedelta(days=i + 1)
                for i in range(num_days_to_check)
            ]:
                plane_blocks: list[tuple[datetime, datetime]] = (
                    get_plane_arrival_and_departure_blocks(d)
                )

                if plane_blocks:
                    # Compute maintenance block start and end time
                    last_maintenance_time = plane_blocks[-1][1]  # Departure end time
                    built_after_last_maintenance = False

            # If no observations have been scheduled since the last maintenance period,
            # check if this observation takes place after the last maintenance period
            if (
                not built_after_last_maintenance
                and p.scheduled_start_datetime >= last_maintenance_time
            ):
                # If so, this observation will have a forced build block
                right_after_maintenance = True
                built_after_last_maintenance = True
            else:
                # Otherwise don't force build block
                right_after_maintenance = False

            last_checked_date = p.scheduled_start_datetime.date()

            # If right after maintenance, force a build block
            if right_after_maintenance:
                p.build_time = BUILD_DURATION

    def clean_up_for_frontend(self, maintenance_on: bool) -> None:
        """Makes a timetable fit for display on the frontend. It:
        - Removes clashes
        - Adds build time after maintenance blocks

        Args:
            maintenance_on (bool): True if maintenance is on, otherwise False.
        """
        self.remove_clashes()
        if maintenance_on:
            self.add_build_time_after_maintenance()


class Timetable(Individual):
    """
    The Timetable class represents a schedule of proposals.
    """

    def __init__(self, schedules: list[Proposal] = []):
        """
        Initialize the Timetable object.

        Args:
            schedules (list[Proposal], optional): A list of Proposal objects to be included in the timetable. Defaults to an empty list.

        Returns:
            None
        """
        global START_DATE, END_DATE, PROPOSALS, MAINTENANCE_ON
        START_DATE, END_DATE, proposals_dict, MAINTENANCE_ON = get_global_vars()
        PROPOSALS = [Proposal.from_dict(p) for p in proposals_dict]

        super(Timetable, self).__init__(schedules)

    def plot(self, filename_suffix: str = ""):
        """
        Generates a weekly timetable plot for the scheduled proposals.It creates a series of weekly timetable plots, one for each week between the START_DATE and END_DATE. Each plot shows the scheduled proposals for that week, with the proposals represented as colored blocks on a grid of days and times. The method uses the schedules attribute of the Timetable object to retrieve the proposal information, and it generates a legend to identify each proposal. The plots are saved as PNG files in the 'outputs' directory, with the file name including the start and end dates of the week.

        Args:
            filename_suffix (str): An optional suffix to be added to the file name of the generated plots.

        Returns:
            None
        """
        global START_DATE, END_DATE, PROPOSALS, MAINTENANCE_ON
        # Define days of the week and colors
        days_of_week = [
            "Sunday",
            "Monday",
            "Tuesday",
            "Wednesday",
            "Thursday",
            "Friday",
            "Saturday",
        ]
        colors = [
            "gray",
            "yellow",
            "blue",
            "red",
            "green",
            "brown",
            "pink",
            "lightgreen",
            "lightblue",
            "wheat",
            "salmon",
            "lightcoral",
            "lightyellow",
        ]

        # Calculate the number of weeks between the start and end dates
        num_weeks = (END_DATE - START_DATE).days // 7 + 1

        # Get total number of scheduled proposals
        total_scheduled_proposals = sum(
            1
            for schedule in self.schedules
            if schedule.scheduled_start_datetime is not None
        )

        for week_num in range(num_weeks):
            # Calculate the start and end dates of the current week
            week_start_date = START_DATE + timedelta(days=week_num * 7)
            week_end_date = week_start_date + timedelta(days=6)

            # Create a figure for plotting
            fig, ax = plt.subplots(figsize=(12, 8))

            # Dictionary to hold color legend
            legend_dict = {}

            # Total number of proposals
            total_proposals = len(self.schedules)
            scheduled_proposals = 0

            # Iterate through schedules to plot each proposal
            for idx, proposal in enumerate(self.schedules):
                if (
                    proposal.scheduled_start_datetime is not None
                    and week_start_date
                    <= proposal.scheduled_start_datetime.date()
                    <= week_end_date
                ):
                    scheduled_proposals += 1  # Count scheduled proposals
                    end_datetime = proposal.scheduled_start_datetime + timedelta(
                        seconds=proposal.simulated_duration
                    )

                    # Calculate the day of the week and time for plotting
                    day_index = (
                        proposal.scheduled_start_datetime.weekday()
                    )  # Monday is 0 and Sunday is 6
                    start_time = (
                        proposal.scheduled_start_datetime.hour
                        + proposal.scheduled_start_datetime.minute / 60.0
                    )
                    end_time = end_datetime.hour + end_datetime.minute / 60.0

                    # Randomly select a color for the block
                    color = colors[idx % len(colors)]

                    # Handle overnight events
                    if (end_time - start_time) < 0:
                        # Draw the first rectangle for the current day
                        ax.fill_between(
                            [day_index - 0.5, day_index + 0.5],
                            [start_time, start_time],
                            [24, 24],
                            color=color,
                            edgecolor="black",
                            linewidth=0.5,
                            alpha=0.25,
                        )
                        # Draw the second rectangle for the next day
                        next_day_index = (
                            day_index + 1
                        )  # Wrap around to the start of the week
                        next_start_time = 0  # Start at the bottom of the next day
                        if next_day_index < 7:
                            ax.fill_between(
                                [next_day_index - 0.5, next_day_index + 0.5],
                                [next_start_time, next_start_time],
                                [end_time, end_time],
                                color=color,
                                edgecolor="black",
                                linewidth=0.5,
                                alpha=0.25,
                            )

                        # Place index text in the first rectangle
                        ax.text(
                            day_index,
                            (start_time + 24) / 2,
                            str(idx),
                            ha="center",
                            va="center",
                            fontsize=10,
                            color="black",
                        )
                        if next_day_index < 7:
                            # Place index text in the second rectangle
                            ax.text(
                                next_day_index,
                                (next_start_time + end_time) / 2,
                                str(idx),
                                ha="center",
                                va="center",
                                fontsize=10,
                                color="black",
                            )

                    else:
                        # Plot the block for the proposal with a black border and 25% opacity
                        ax.fill_between(
                            [day_index - 0.5, day_index + 0.5],
                            [start_time, start_time],
                            [end_time, end_time],
                            color=color,
                            edgecolor="black",
                            linewidth=0.5,
                            alpha=0.25,
                        )

                        # Place index text inside the rectangle
                        ax.text(
                            day_index,
                            (start_time + end_time) / 2,
                            str(idx),
                            ha="center",
                            va="center",
                            fontsize=10,
                            color="black",
                        )

                    # Add to legend with index and email
                    legend_key = f'{idx} {proposal.owner_email.split("@")[0].split(".")[0]} {proposal.lst_start_time.strftime("%H:%M:%S")} {proposal.lst_start_end_time.strftime("%H:%M:%S")} {proposal.night_obs} {proposal.avoid_sunrise_sunset}'
                    if legend_key not in legend_dict:
                        legend_dict[legend_key] = color

                    print(
                        f"{idx}\t{day_index}\t{start_time:0.2f}\t{end_time:0.2f}\t\t{(end_time - start_time):0.2f}"
                    )

            # Set the x-axis and y-axis limits and labels
            ax.set_xticks(range(len(days_of_week)))
            ax.set_xticklabels(days_of_week)
            ax.set_xlabel("Days of the Week")
            ax.set_ylabel("Time (hours)")
            ax.set_ylim(0, 24)

            # Update the title to include scheduled proposals count
            ax.set_title(
                f"Weekly Timetable: {scheduled_proposals} of {total_scheduled_proposals} over {total_proposals} Proposals (Week {week_num + 1})",
                fontsize=16,
            )

            # Add gridlines for better readability
            ax.yaxis.grid(True)

            # Create a legend outside the plot
            handles = [
                plt.Rectangle((0, 0), 1, 1, color=color)
                for color in legend_dict.values()
            ]
            ax.legend(
                handles,
                legend_dict.keys(),
                title="Proposals",
                loc="upper left",
                bbox_to_anchor=(1, 1),
            )

            # Save the plot to a file
            filename = f"outputs/week_{week_start_date.strftime('%Y-%m-%d')}_{week_end_date.strftime('%Y-%m-%d')}{filename_suffix}.png"
            plt.tight_layout()
            plt.savefig(filename, dpi=200)  # Save the figure as a PNG file
            plt.close(fig)  # Close the figure to free up memory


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
            fitness_population = [
                (ind.compute_fitness(), ind) for ind in self.population
            ]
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
            for i in range(
                int(self.num_of_individuals * crossover_rate), self.num_of_individuals
            ):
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


def full_timetable(
    num_of_individuals: int = 10,
    num_of_generations: int = 5000,
    initial_individuals: list[Individual] = [],
) -> list[Proposal]:
    ga = Genetic_Algorithm(
        num_of_individuals=num_of_individuals,
        num_of_generations=num_of_generations,
        initial_individuals=initial_individuals,
    )
    return ga.run().schedules


def total_hours(time: time) -> float:
    return timedelta(
        hours=time.hour, minutes=time.minute, seconds=time.second
    ).total_seconds() / (60 * 60)


def daily_timetables_combined(
    num_of_individuals: int = 10, num_of_generations: int = 1000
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
                set(hourly_proposals_distribution[h]) - scheduled_idxs - set(daily_idxs)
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
                    if p.all_constraints_met(start_dt) or p.all_constraints_met(end_dt):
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
                1, math.ceil(PROPOSALS[selected_idx].simulated_duration / 3600)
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
            proposals=[p.to_dict() for p in daily_proposals],
        )

        ga = Genetic_Algorithm(
            num_of_individuals=5, num_of_generations=100, initial_individuals=[]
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
        proposals=[p.to_dict() for p in PROPOSALS],
    )

    ga_final = Genetic_Algorithm(
        num_of_individuals=num_of_individuals,
        num_of_generations=num_of_generations,
        initial_individuals=[Individual(schedules=PROPOSALS)],
    )

    final_individual = ga_final.run()
    final_individual.clean_up_for_frontend(maintenance_on=MAINTENANCE_ON)
    final_schedule = final_individual.schedules

    # restore globals (important for caller)
    update_global_vars(
        start_date=START_DATE,
        end_date=END_DATE,
        maintenance_on=MAINTENANCE_ON,
        proposals=[p.to_dict() for p in PROPOSALS],
    )

    return final_schedule


def main():
    START_DATE, END_DATE, proposals_dict, MAINTENANCE_ON = get_global_vars()

    PROPOSALS = [Proposal.from_dict(p) for p in proposals_dict]
    initial_individuals: list[Individual] = []

    scheduled_proposals = full_timetable(
        num_of_individuals=10,
        num_of_generations=10000,
        initial_individuals=initial_individuals,
    )
    # scheduled_proposals = daily_timetables_combined(num_of_individuals=10, num_of_generations=500)


if __name__ == "__main__":
    main()
