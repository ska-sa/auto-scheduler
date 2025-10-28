import random
import copy
from datetime import date, datetime, timedelta
from .proposal import Proposal
from katmlutils.utils import get_global_vars    

START_DATE: date = date.today()
END_DATE: date = date.today()
PROPOSALS: list[Proposal] = []
BUILD_DURATION: int = 30 * 60  # 30 minutes in seconds

def generate_random_date() -> date:
    """
    Randomly generates a date between START_DATE and END_DATE.

    Args:
        None

    Returns:
        date: A randomly generated date between START_DATE and END_DATE.
    """
    delta_days: int = (END_DATE - START_DATE).days
    days: int = random.randint(0, delta_days)
    return START_DATE + timedelta(days=days)

def generate_random_start_datetime(proposal: Proposal) -> datetime|None:
    """
    Generates a random start datetime for a proposal, ensuring that all constraints are met.

    Args:
        proposal (Proposal): The proposal object for which to generate a random start datetime.

    Returns:
        datetime|None: A randomly generated start datetime that meets all constraints, or None if no valid datetime could be found.
    """
    for _ in range(5):
        start_date = generate_random_date()
        for _ in range(30):
            # Attempting to randomly generate seconds offsets 30 times for this start date
            proposed_start_datetime:datetime = datetime.combine(date=start_date, time=datetime.min.time()) + timedelta(seconds=random.randint(0, 24 * 60 * 60))
            if proposal.all_constraints_met(proposed_start_datetime):
                return proposed_start_datetime
    return None

class Individual:
    """
    An Individual represents a candidate solution in an optimization problem, typically in the context of evolutionary algorithms.
    """
    def __init__(self, schedules: list[Proposal] = []):
        """
        Initialize an Individual object.

        Args:
            schedules (list[Schedule], optional): A list of Schedule objects associated with the Individual. If not provided, the `generate()` method will be called to generate the schedules.

        Returns:
            None
        """
        global START_DATE, END_DATE, PROPOSALS
        START_DATE, END_DATE, proposals_dict = get_global_vars()
        PROPOSALS = [Proposal.from_dict(p) for p in proposals_dict]
        self.schedules: list[Proposal] = []
        if schedules == []:
            self.generate()
        else:
            self.schedules = schedules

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
            start_datetime = generate_random_start_datetime(proposal) if random.random() > 0.25 else None
            schedule_proposal: Proposal = proposal
            schedule_proposal.scheduled_start_datetime = start_datetime
            self.schedules.append(schedule_proposal)
        return
        
    def compute_fitness(self) -> float:
        """
        Compute the fitness of the Individual based on the scheduled proposals and potential clashes.

        Args:
            None

        Returns:
            float: The fitness score of the Individual, ranging from 0.0 (worst) to 1.0 (best).
        """
        total_proposal_duration: int = 0
        total_clash_time: float = 0
        total_unscheduled_time: int = 0
        num_scheduled_proposals: int = 0
        latest_resources_list: list[str] = list()
        latest_pool_list: list[str] = list()

        # Use a sorted copy to avoid mutating the original list order
        sorted_schedules = sorted(self.schedules, key=lambda p: p.scheduled_start_datetime or datetime.max)
        n: int = len(sorted_schedules)

        for i in range(n):
            p1 = sorted_schedules[i]
            total_proposal_duration += p1.simulated_duration

            if p1.scheduled_start_datetime is None:
                total_unscheduled_time += p1.simulated_duration
                # Reset build_time if unscheduled (optional)
                p1.build_time = 0
                continue
            
            num_scheduled_proposals += 1

            p1_resources_list, p1_pool_list = p1.get_build_info()
            p1_build_time = 0

            # Check if build required (first scheduled or resources changed)
            if not latest_resources_list or not latest_pool_list \
            or not set(p1_resources_list).issubset(latest_resources_list) \
            or not set(p1_pool_list).issubset(latest_pool_list):
                latest_resources_list = p1_resources_list
                latest_pool_list = p1_pool_list
                p1_build_time = BUILD_DURATION

            p1.build_time = p1_build_time  # Update build time directly on proposal

            p1_start_with_build = p1.scheduled_start_datetime - timedelta(seconds=p1_build_time)
            p1_end = p1.scheduled_start_datetime + timedelta(seconds=p1.simulated_duration)

            for j in range(i + 1, n):
                p2 = sorted_schedules[j]

                if p2.scheduled_start_datetime is None:
                    # Reset build_time if unscheduled (optional)
                    p2.build_time = 0
                    continue

                p2_resources_list, p2_pool_list = p2.get_build_info()
                p2_build_time = 0

                # Check if build needed due to different resources than p1
                if not set(p2_resources_list).issubset(p1_resources_list) or not set(p2_pool_list).issubset(p1_pool_list):
                    p2_build_time = BUILD_DURATION

                p2.build_time = p2_build_time  # Update build time directly on proposal

                p2_start_with_build = p2.scheduled_start_datetime - timedelta(seconds=p2_build_time)
                p2_end = p2.scheduled_start_datetime + timedelta(seconds=p2.simulated_duration)

                # Calculate overlap/clash time
                overlap_start = max(p1_start_with_build, p2_start_with_build)
                overlap_end = min(p1_end, p2_end)
                clash_time = max(0, (overlap_end - overlap_start).total_seconds())
                total_clash_time += clash_time

        if num_scheduled_proposals == 0:
            return 0.0

        fitness = (total_proposal_duration - total_clash_time) / total_proposal_duration
        fitness *= (0.95 ** (len(self.schedules) - num_scheduled_proposals))

        return fitness

    def crossover(self, schedules: list[Proposal]) -> list[Proposal]:
        """
        Perform crossover between the schedules of the current Individual and the provided schedules.

        Args:
            schedules (list[Proposa]): The schedules of another Individual to be used in the crossover operation.

        Returns:
            list[Proposal]: The offspring's schedules resulting from the crossover operation.
        """
        offspring_schedules: list[Proposal] = list()
        for schedule_1, schedule_2 in zip(self.schedules, schedules):
            offspring_schedules.append(schedule_1 if random.random() > 0.5 else schedule_2)
        return offspring_schedules
    
    def mutation(self, mutation_rate: float = 0.3) -> None:
        """
        Perform mutation on the schedules of the Individual.

        Args:
            mutation_rate (float, optional): The rate of mutation, ranging from 0.0 to 1.0. Defaults to 0.3.

        Returns:
            None
        """
        num_of_mutable_schedules: int = int(len(self.schedules) * mutation_rate)
        mutation_indexes: list[int] = list()  # Use a set for unique mutation indexes

        # Before mutation copy schedules and fitness
        schedules_before_mutation: list[Proposal] = copy.deepcopy(self.schedules)
        schedules_to_mutate: list[Proposal] = copy.deepcopy(self.schedules)
        fitnes_before_mutation: float = self.compute_fitness()

        while len(mutation_indexes) < num_of_mutable_schedules:
            mutation_index = random.randint(0, len(self.schedules) - 1)
            
            if mutation_index not in mutation_indexes:
                proposal: Proposal = schedules_to_mutate[mutation_index]
                proposed_start_datetime: datetime|None = proposal.scheduled_start_datetime

                # Setting higher mutation chance for unscheduled proposals, and lower for scheduled ones
                threshold = 0.25 if proposal.scheduled_start_datetime is None else 0.75
                if random.random() > threshold:
                    proposed_start_datetime = generate_random_start_datetime(proposal) if random.random() > 0.25 else None  # Compute new start_datetime

                # Mutate the schedule
                schedules_to_mutate[mutation_index].scheduled_start_datetime = proposed_start_datetime  # Mutate the start_datetime at this mutation index
                mutation_indexes.append(mutation_index)

        # After mutation
        self.schedules = schedules_to_mutate
        fitnes_after_mutation: float = self.compute_fitness()
        
        # Randomly decide wether to revert mutation that worsen the fitness
        if random.random() > 0.25 and fitnes_before_mutation > fitnes_after_mutation:
            self.schedules = schedules_before_mutation
        return