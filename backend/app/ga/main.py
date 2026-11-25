import math
import random
from copy import deepcopy
from matplotlib import pyplot as plt
from timeit import default_timer as timer
from datetime import date, datetime, timedelta, time

from ..models.unavailable_time import UnavailableTime
from ..models.proposal import Proposal
from ..utils import phase_up
from katmlutils.utils import (
    get_global_vars,
    update_global_vars,
    BUILD_DURATION,
)


START_DATE: date = date.today()
END_DATE: date = date.today()
PROPOSALS: list[Proposal] = []
UNAVAILABLE_TIMES: list[UnavailableTime] = []


def _is_time_available(candidate_start: datetime, candidate_end: datetime) -> bool:
    """
    Checks whether a candidate observation window overlaps with any globally (e.g. maintenance, flights, blackout windows).

    Args:
        candidate_start (datetime): Proposed observation start datetime.
        candidate_end (datetime): Proposed observation end datetime.

    Returns:
        bool: True if the candidate window does not overlap with any unavailable
        time block, False otherwise.
    """
    for unavailable_time in UNAVAILABLE_TIMES:
        if candidate_start < unavailable_time.end_datetime and candidate_end > unavailable_time.start_datetime:
            return False
            
    return True

class Individual:
    """
    An Individual represents a candidate solution in an optimization problem, which constructs schedules chronologically to guarantee zero clashes.
    """

    def __init__(self, schedules: list[Proposal] | None = None):
        """
        Initialize an Individual object.

        Args:
            schedules (list[Schedule], optional): A list of Schedule objects associated with the Individual. If not provided, the `generate()` method will be called to generate the schedules.

        Returns:
            None
        """
        global START_DATE, END_DATE, PROPOSALS, UNAVAILABLE_TIMES
        START_DATE, END_DATE, proposals_dict, _ = get_global_vars()
        PROPOSALS = [Proposal.from_dict(p) for p in proposals_dict]
        self.schedules: list[Proposal] = []

        if schedules is None:
            self.schedules = deepcopy(PROPOSALS)
            self.generate()
        else:
            self.schedules = schedules

        # Metrics related attributs
        self.total_num_of_proposals: int = len(self.schedules)
        self.total_num_of_scheduled_proposals: int = 0
        self.total_available_time: int = ((END_DATE - START_DATE).days + 1) * 24 * 60 * 60
        self.total_scheduled_time: int = 0
        self.unscheduled_idxs: set[int] = set()


    def generate(self) -> None:
        """
        Starts chronological packing from the beginning of the timetable.
        
        Args:
            None
        
        Returns:
            None
        """
        start_datetime: datetime = datetime.combine(START_DATE, datetime.min.time())
        end_datetime: datetime = datetime.combine(END_DATE, datetime.max.time())
        self._fill_timeline(start_datetime, end_datetime)

    def _fill_timeline(self, start_datetime: datetime, end_datetime: datetime) -> None:
        """
        Iterate from left (start datetime) to right (end datetime), then add a gap (white space) or the next valid proposal to ensure high utilization without clashes.

        Args:
            start_datetime (datetime): Start datetime range.
            end_datetime (datetime): End datetime range.
        
        Returns:
            None
        """
        unscheduled = [p for p in self.schedules if p.scheduled_start_datetime is None]

        latest_resources_list: list[str] = []
        latest_pool_list: list[str] = []
        # True after an unavailable block until the next proposal
        crossed_unavailable_time: bool = False

        while start_datetime < end_datetime and unscheduled:
            # 0. Skip past any unavailable block the clock is currently inside
            in_unavailable_time: bool = False
            for unavailable_time in UNAVAILABLE_TIMES:
                if unavailable_time.start_datetime <= start_datetime < unavailable_time.end_datetime:
                    start_datetime = unavailable_time.end_datetime
                    in_unavailable_time = True
                    crossed_unavailable_time = True
                    break
            if in_unavailable_time:
                continue

            # 1. Option for random white space to ensure genetic diversity
            if random.random() < 0.15:  # 15% chance to inject a random gap
                gap_minutes = random.randint(1, 60)
                start_datetime += timedelta(minutes=gap_minutes)
                continue

            # 2. Try a few random proposals before giving up on this timestep
            scheduled_this_step: bool = False
            num_tries: int = min(5, len(unscheduled))

            for p in random.sample(unscheduled, num_tries):
                p_resources, p_pools = p.get_build_info()

                # A build block is required after an unavailable block, even if the proposals uses same resources
                needs_build = crossed_unavailable_time or not (
                    latest_resources_list and latest_pool_list and
                    set(p_resources).issubset(latest_resources_list) and
                    set(p_pools).issubset(latest_pool_list)
                )
                build_time: int = BUILD_DURATION if needs_build else 0
                phase_up_time = (
                    phase_up.PHASE_UP_DURATION
                    if phase_up.requires_phase_up(p.instrument_product) else 0
                )

                # Reserve both preparation blocks before the observation.
                candidate_start_datetime: datetime = start_datetime + timedelta(seconds=build_time + phase_up_time)
                candidate_end_datetime: datetime = candidate_start_datetime + timedelta(seconds=p.simulated_duration)

                if (
                    candidate_end_datetime > end_datetime
                    or candidate_end_datetime.date() != candidate_start_datetime.date()
                ):
                    continue

                # Include all preparation time when checking for unavailable periods.
                if p.all_constraints_met(candidate_start_datetime) and _is_time_available(start_datetime, candidate_end_datetime):
                    p.scheduled_start_datetime = candidate_start_datetime
                    p.build_time = build_time
                    p.phase_up_time = phase_up_time

                    # Advance clock to the end of this proposal
                    start_datetime = candidate_end_datetime
                    latest_resources_list = p_resources
                    latest_pool_list = p_pools
                    crossed_unavailable_time = False

                    unscheduled.remove(p)
                    scheduled_this_step = True
                    break

            # 3. If nothing fits after all tries, advance by 1 minute
            if not scheduled_this_step:
                start_datetime += timedelta(minutes=1)

    def compute_fitness(self) -> float:
        """
        Calculates fitness as a product of Time Utilization (for reducing gaps) and Schedule Ratio (for scheduling more blocks).

        Args:
            None
        
        Returns:
            fitness (float): A product of two objectives Time Utilization and Schedule Ratio of a timetable.
        """
        # Reset the metrics first
        self.total_num_of_scheduled_proposals = 0
        self.total_scheduled_time = 0 
        self.unscheduled_idxs.clear()

        idx: int = 0
        while idx < len(self.schedules):
            # Must check if the datetime is not None, not the proposal object itself
            if self.schedules[idx].scheduled_start_datetime is not None:
                self.total_num_of_scheduled_proposals += 1 
                self.total_scheduled_time += (
                    self.schedules[idx].simulated_duration
                    + self.schedules[idx].build_time
                    + self.schedules[idx].phase_up_time
                )
            else:
                self.unscheduled_idxs.add(idx)
            idx += 1

        # Calculate Time Utilization [0, 1]
        time_utilization: float = self.total_scheduled_time / self.total_available_time if self.total_available_time else 0
        
        # Calculate Schedule Ratio [0, 1]
        schedule_ratio: float = self.total_num_of_scheduled_proposals / self.total_num_of_proposals if self.total_num_of_proposals else 0

        fitness: float = time_utilization * schedule_ratio

        return fitness

    def crossover(self, other_schedules: list[Proposal]) -> list[Proposal]:
        """
        A Crossover that picks a random pivot datetime, then copies current schedules before the pivot datetime and the rest from the other schedules.

        Args:
            other_schedules (list[Proposal]): Schedules from the other timetable.
            
        Returns:
            new_schedules (list[Proposal]): A list of schedules comprised of schedules from current and other schedules.
        """
        random_offset = random.randint(0, self.total_available_time)
        pivot_datetime: datetime = datetime.combine(START_DATE, datetime.min.time()) + timedelta(seconds=random_offset)

        new_schedules: list[Proposal] = []
        idx: int = 0
        while idx < len(self.schedules):
            p = self.schedules[idx]
            other_p = other_schedules[idx]

            # Keep from this individual if it is scheduled and finishes before the pivot
            if p.scheduled_start_datetime is not None and (p.scheduled_start_datetime + timedelta(seconds=p.simulated_duration)) < pivot_datetime:
                new_schedules.append(deepcopy(p))
            # Keep from the other individual only if all preparation starts after the pivot.
            elif other_p.scheduled_start_datetime is not None and (other_p.scheduled_start_datetime - timedelta(seconds=other_p.build_time + other_p.phase_up_time)) >= pivot_datetime:
                new_schedules.append(deepcopy(other_p))
            else:
                unscheduled_p = deepcopy(other_p)
                unscheduled_p.scheduled_start_datetime = None
                unscheduled_p.build_time = 0
                unscheduled_p.phase_up_time = 0
                new_schedules.append(unscheduled_p)
            idx += 1
        return new_schedules

    def mutation(self, mutation_rate: float = 0.3) -> None:
        """
        Mutates an individual by picking a random pivot datetime, clears the schedule to the right of it, and schedules the remaining time using `_fill_timeline`.

        Args:
            mutation_rate (float): A probability that an individual will undergo mutation.
            
        Returns:
            None
        """
        if random.random() > mutation_rate:
            return

        random_offset = random.randint(0, self.total_available_time)
        pivot_datetime: datetime = datetime.combine(START_DATE, datetime.min.time()) + timedelta(seconds=random_offset)
        
        idx: int = 0
        while idx < len(self.schedules):
            p = self.schedules[idx]
            # Safely check if scheduled and if the block crosses the pivot time
            if p.scheduled_start_datetime is not None:
                if (p.scheduled_start_datetime + timedelta(seconds=p.simulated_duration)) >= pivot_datetime:
                    # Update the metrics
                    self.unscheduled_idxs.add(idx)
                    self.total_num_of_scheduled_proposals -= 1
                    self.total_scheduled_time -= (p.simulated_duration + p.build_time + p.phase_up_time)
                    # Unschedule this proposal
                    p.scheduled_start_datetime = None
                    p.build_time = 0
                    p.phase_up_time = 0
            idx += 1

        # Repack the rest of the timeline
        end_datetime: datetime = datetime.combine(END_DATE, datetime.max.time())
        self._fill_timeline(pivot_datetime, end_datetime)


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
        global START_DATE, END_DATE, PROPOSALS
        START_DATE, END_DATE, proposals_dict, _ = get_global_vars()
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
        global START_DATE, END_DATE, PROPOSALS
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
        unavailable_times: list[UnavailableTime] = [],
    ) -> None:
        """
        Initializes the Genetic_Algorithm with the given parameters.

        Args:
            initial_individuals (list[Individual], optional): A list of initial Individuals to start the genetic algorithm.
            num_of_individuals (int, optional): The number of Individuals in the population. Defaults to 10.
            num_of_generations (int, optional): The number of generations to evolve the population. Defaults to 1000.
            unavailable_times (list[UnavailableTime], optional): A list of UnavailableTime objects representing the unavailable time slots.

        Returns:
            None
        """
        global UNAVAILABLE_TIMES
        self.num_of_individuals = num_of_individuals
        self.num_of_generations = num_of_generations
        self.population: list[Individual] = []

        UNAVAILABLE_TIMES = unavailable_times

        # initialize population
        if initial_individuals is not None:
            self.population = list(initial_individuals)  # defensive copy

        # fill if not enough
        while len(self.population) < num_of_individuals:
            self.population.append(Individual())

    def run(self, verbose: bool = True):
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
                    f"Schedule Ratio: {best_ind.total_num_of_scheduled_proposals}/{best_ind.total_num_of_proposals} | "
                    f"Time Utilization: {best_ind.total_scheduled_time}/{best_ind.total_available_time} | "
                    f"Iteration Time: {gen_time:.4f}s"
                )

        print(
            f"[INFO] Best: {best_fitness:.4f} | "
            f"Schedule Ratio: {best_ind.total_num_of_scheduled_proposals}/{best_ind.total_num_of_proposals} | "
            f"Time Utilization: {best_ind.total_scheduled_time}/{best_ind.total_available_time}"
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

    START_DATE, END_DATE, proposals_dict, _ = get_global_vars()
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
            proposals=[p.to_dict() for p in daily_proposals],
        )

        ga = Genetic_Algorithm(
            num_of_individuals=5, num_of_generations=100, initial_individuals=[]
        )

        best_daily_ind = ga.run()
        best_daily = best_daily_ind.schedules

        best_by_id = {p.id: p for p in best_daily}

        # ONLY non-clashing scheduled proposals
        for idx in daily_idxs:
            pid = PROPOSALS[idx].id

            if pid not in best_by_id:
                continue

            scheduled_dt = best_by_id[pid].scheduled_start_datetime

            if scheduled_dt is not None:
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
        proposals=[p.to_dict() for p in PROPOSALS],
    )

    ga_final = Genetic_Algorithm(
        num_of_individuals=num_of_individuals,
        num_of_generations=num_of_generations,
        initial_individuals=[Individual(schedules=PROPOSALS)],
    )

    final_individual = ga_final.run()
    final_schedule = final_individual.schedules

    # restore globals (important for caller)
    update_global_vars(
        start_date=START_DATE,
        end_date=END_DATE,
        proposals=[p.to_dict() for p in PROPOSALS],
    )

    return final_schedule


def main():
    START_DATE, END_DATE, proposals_dict, _ = get_global_vars()

    PROPOSALS = [Proposal.from_dict(p) for p in proposals_dict]
    initial_individuals: list[Individual] = []

    scheduled_proposals = full_timetable(
        num_of_individuals=10,
        num_of_generations=250,
        initial_individuals=initial_individuals,
    )
    #scheduled_proposals = daily_timetables_combined(num_of_individuals=10, num_of_generations=500)


if __name__ == "__main__":
    main()
