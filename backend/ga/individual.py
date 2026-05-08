import random
from copy import deepcopy
from datetime import date, datetime, timedelta, time
from .proposal import Proposal, get_plane_arrival_and_departure_blocks, BUILD_DURATION
from katmlutils.utils import get_global_vars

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
    all_dates = [
        START_DATE + timedelta(days=i)
        for i in range(total_days)
    ]
    random_dates = random.sample(all_dates, k=num_dates_to_try)

    for observation_date in random_dates:
        # Get LST windows for the proposal on the selected observation date
        lst_windows: list[tuple[datetime, datetime]] = proposal.get_utc_windows(observation_date)

        random.shuffle(lst_windows)

        for lst_window_start_utc, lst_window_end_utc in lst_windows:
            available_window_minutes = int((lst_window_end_utc - lst_window_start_utc).total_seconds()) // 60
            offset_minutes: int = random.randint(0, available_window_minutes)
            candidate_start_datetime: datetime = lst_window_start_utc + timedelta(minutes=offset_minutes)
            candidate_end_datetime: datetime = candidate_start_datetime + timedelta(seconds=proposal.simulated_duration)
            if proposal.all_constraints_met(candidate_start_datetime, MAINTENANCE_ON) and candidate_end_datetime.date() <= END_DATE:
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
        self.id_to_idx: dict[int, int] = {p.id: idx for idx, p in enumerate(self.schedules)}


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
            schedule_proposal: Proposal = deepcopy(proposal) # Creating a copy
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
            self.schedules,
            key=lambda p: p.scheduled_start_datetime or datetime.max
        )
        scheduled: list[Proposal] = [p for p in proposals if p.scheduled_start_datetime is not None]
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

            start_with_build = p.scheduled_start_datetime - timedelta(seconds=build_time)
            end =  p.scheduled_start_datetime + timedelta(seconds=p.simulated_duration)

            starts.append(start_with_build)
            ends.append(end)

            # Total scheduled durations
            total_scheduled += p.simulated_duration + build_time

        # Update count of the number of scheduled proposals
        self.total_num_of_scheduled_proposals = len(scheduled)

        # Reset total proposals duration time to total duration for UNSCHEDULED proposals
        self.total_proposals_duration_time = total_scheduled + sum(p.simulated_duration if p.scheduled_start_datetime is None else 0 for p in self.schedules)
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
                    for k in [i, j]: # Add both proposals to clash context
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
        #fitness: float = (self.total_scheduled_non_clash_time / self.total_proposals_duration_time) 

        # Fitness (Clash Strict 1) 230/254
        #fitness: float = (self.total_num_of_scheduled_proposals - self.total_num_of_clashes) / self.total_num_of_proposals

        # Fitness (Clash Strict 2) 227/224. Aim of this fitness function is to minimize number of unscheduled and clashing proposals*
        fitness: float = 1 / (1 + self.total_num_of_proposals - self.total_num_of_scheduled_proposals + self.total_num_of_clashes)
        
        # Fitness (Balanced Time and Clash) 224/254
        #fitness: float = (self.total_scheduled_non_clash_time / self.total_proposals_duration_time) * ((self.total_num_of_proposals - self.total_num_of_clashes) / (self.total_num_of_proposals))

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
            offspring_schedules.append(deepcopy(schedule)) # Creating a copy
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
        if n == 0: # Exit if individual has no schedules
            return
        num_mutations: int = 1
        indexes: list[int] = random.sample(range(n), num_mutations) 

        if self.clash_idxs:
            indexes.append(
                random.choice(seq=list(self.clash_idxs))
            )
        if self.unscheduled_idxs:
            indexes.append(
                random.choice(seq=list(self.unscheduled_idxs))
            )
        for idx in set(indexes):
            p = self.schedules[idx]
            p.scheduled_start_datetime = generate_random_start_datetime(p) if random.random() > 0.1 else None 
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
        """Makes sure that every observation that follows straight after a maintenance period has a build block.
        """

        # Sorting the schedules  and making a copy as to avoid mutating the original schedule list
        proposals = sorted(
            self.schedules,
            key=lambda p: p.scheduled_start_datetime or datetime.max
        )
        scheduled: list[Proposal] = [p for p in proposals if p.scheduled_start_datetime is not None]
        
        last_maintenance_time: datetime = datetime.combine(START_DATE, time())
        last_checked_date: date = START_DATE - timedelta(days=1)
        built_after_last_maintenance: bool = False # Whether another observation has been scheduled since the last maintenance period

        for p in scheduled:

            num_days_to_check = (p.scheduled_start_datetime.date() - last_checked_date).days
            for d in [last_checked_date + timedelta(days=i+1) for i in range(num_days_to_check)]:
                plane_blocks: list[tuple[datetime, datetime]] = get_plane_arrival_and_departure_blocks(d)

                if plane_blocks:
                    # Compute maintenance block start and end time
                    last_maintenance_time = plane_blocks[-1][1]   # Departure end time
                    built_after_last_maintenance = False

            # If no observations have been scheduled since the last maintenance period,
            # check if this observation takes place after the last maintenance period
            if not built_after_last_maintenance and p.scheduled_start_datetime >= last_maintenance_time:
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
