import random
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

def generate_random_start_datetime(proposal: Proposal) -> datetime | None:
    """
    Generates a random start datetime for a proposal, ensuring that all constraints are met.

    Args:
        proposal (Proposal): The proposal object for which to generate a random start datetime.

    Returns:
        datetime|None: A randomly generated start datetime that meets all constraints, or None if no valid datetime could be found.
    """
    observation_date: date = generate_random_date()
    # Get LST windows for the proposal on the selected observation date
    lst_windows = proposal.get_utc_windows(observation_date)

    for lst_window_start_utc, lst_window_end_utc in lst_windows:
        available_window_seconds = int((lst_window_end_utc - lst_window_start_utc).total_seconds())

        random_offset_seconds = random.randint(0, available_window_seconds)


        # Try start times at beginning, random offset, and end of the window (minus proposal duration)
        candidate_offsets = {0, random_offset_seconds, available_window_seconds}

        for offset_seconds in candidate_offsets:
            candidate_start_datetime = lst_window_start_utc + timedelta(seconds=offset_seconds)
            if proposal.all_constraints_met(candidate_start_datetime):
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
        global START_DATE, END_DATE, PROPOSALS
        START_DATE, END_DATE, proposals_dict, IS_FLIGHT= get_global_vars()

        print(START_DATE, END_DATE, IS_FLIGHT)
        PROPOSALS = [Proposal.from_dict(p) for p in proposals_dict]
        self.schedules: list[Proposal] = []

        if schedules is None:
            if IS_FLIGHT == True:
                Proposal.add_flight_block(self,START_DATE, END_DATE, PROPOSALS)
            self.generate()
        else:
            self.schedules = schedules

        # Metrics related attributs
        self.total_num_of_proposals: int = len(self.schedules)
        self.total_num_of_scheduled_proposals: int = 0
        self.total_scheduled_non_clash_time: int = 0
        self.total_proposals_duration_time: int = 0
        self.total_num_of_clashes: int = 0
        self.clash_ids: list[int] = []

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
            schedule_proposal: Proposal = Proposal(**vars(proposal)) # Creating a copy
            schedule_proposal.scheduled_start_datetime = start_datetime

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
        # Build-aware start and end times
        starts: list[datetime] = []
        ends: list[datetime] = []

        # Keeping track of previous build info
        latest_resources_list: list[str] = list()
        latest_pool_list: list[str] = list()

        # Sorting the schedules  and making a copy as to avoid mutating the original schedule list
        proposals = sorted(
            self.schedules,
            key=lambda p: p.scheduled_start_datetime or datetime.max
        )
        scheduled: list[Proposal] = [p for p in proposals if p.scheduled_start_datetime is not None and p.proposal_id != "Plane on Site"]
        print('scheduled :',len(scheduled))
        total_scheduled: int = 0

        for p in scheduled:
            build_time = 0
             # Skip build time for this flight block
            
            p.build_time = 0

            start = p.scheduled_start_datetime
            end = start + timedelta(seconds=p.simulated_duration)

            starts.append(start)
            ends.append(end)
            
            if p.proposal_id != "Plane on Site":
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

                start_with_build = p.scheduled_start_datetime - timedelta(seconds=build_time)
                end =  p.scheduled_start_datetime + timedelta(seconds=p.simulated_duration)

                starts.append(start_with_build)
                ends.append(end)

                # Total scheduled durations
                total_scheduled += p.simulated_duration + build_time

        # Update count of the number of scheduled proposals
        self.total_num_of_scheduled_proposals = len(scheduled)

        # Reset number of clashes counter
        self.total_num_of_clashes = 0

        # Reset clash ids
        self.clash_ids = []

        # Reset total proposals duration time to total duration for UNSCHEDULED proposals
        self.total_proposals_duration_time = total_scheduled + sum(p.simulated_duration if p.scheduled_start_datetime is None and p.proposal_id != "Plane on Site" else 0 for p in self.schedules)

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
                    self.total_num_of_clashes += 1
                    self.clash_ids.extend([scheduled[i].id, scheduled[j].id])
                elif starts[j] >= ends[i]:  
                    break 

                

        # Non-clashing scheduled time
        self.total_scheduled_non_clash_time = int(max(0.0, total_scheduled - total_clash))

        # Final fitness
        fitness: float = self.total_scheduled_non_clash_time / self.total_proposals_duration_time

        # Clamp safe range
        return max(0.0, min(1.0, fitness))
    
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
            offspring_schedules.append(Proposal(**vars(schedule))) # Creating a copy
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
        num_mutations: int = int(n * mutation_rate) 
        indexes: list[int] = random.sample(range(n), num_mutations) 
        for idx in indexes:
            p = self.schedules[idx]
            proposed_start_datetime = generate_random_start_datetime(p) if random.random() > 0.25 else None
            p.scheduled_start_datetime = proposed_start_datetime
        return