from datetime import date, datetime, timedelta
import random
from ga import Proposal, Individual, Genetic_Algorithm, update_global_vars, parse_time
from model import ProposalModel, TimetableModel

def proposal_model_to_proposal(proposal_model: ProposalModel) -> Proposal:
    """Converts a ProposalModel instance to a Proposal instance."""
    return Proposal(
        id=int(proposal_model.id),
        description=proposal_model.description,
        proposal_id=proposal_model.proposal_id,
        owner_email=proposal_model.owner_email,
        instrument_product=proposal_model.instrument_product,
        instrument_integration_time=int(proposal_model.instrument_integration_time),
        instrument_band=proposal_model.instrument_band,
        instrument_pool_resources=proposal_model.instrument_pool_resources,
        lst_start_time=parse_time(proposal_model.lst_start),
        lst_start_end_time=parse_time(proposal_model.lst_start_end),
        simulated_duration=int(proposal_model.simulated_duration),
        night_obs=proposal_model.night_obs.lower() == "yes",
        avoid_sunrise_sunset=proposal_model.avoid_sunrise_sunset.lower() == "yes",
        minimum_antennas = int(proposal_model.minimum_antennas) if str(proposal_model.minimum_antennas).isdigit() else 58,
        general_comments=proposal_model.general_comments,
        scheduled_start_datetime=None if proposal_model.scheduled_start_datetime == "" else datetime.strptime(proposal_model.scheduled_start_datetime, "%Y-%m-%d %H:%M:%S")
    )

def proposal_to_proposal_model(proposal: Proposal) -> ProposalModel:
    """Converts a Proposal instance to a ProposalModel instance."""
    return ProposalModel(
        id=str(proposal.id),
        description=proposal.description,
        proposal_id=proposal.proposal_id,
        owner_email=proposal.owner_email,
        instrument_product=proposal.instrument_product,
        instrument_integration_time=str(proposal.instrument_integration_time),
        instrument_band=proposal.instrument_band,
        instrument_pool_resources=proposal.instrument_pool_resources,
        lst_start=proposal.lst_start_time.strftime("%H:%M"),
        lst_start_end=proposal.lst_start_end_time.strftime("%H:%M"),
        simulated_duration=str(proposal.simulated_duration),
        night_obs="yes" if proposal.night_obs else "no",
        avoid_sunrise_sunset="yes" if proposal.avoid_sunrise_sunset else "no",
        minimum_antennas=str(proposal.minimum_antennas),
        general_comments=proposal.general_comments,
        scheduled_start_datetime=proposal.scheduled_start_datetime.strftime("%Y-%m-%d %H:%M:%S") if proposal.scheduled_start_datetime else ""
    )

def generate_timetable(
    timetable_id: int,
    timetable_name: str,
    start_date: date,
    end_date: date,
    proposal_models: list[ProposalModel]
) -> TimetableModel:
    proposals: list[Proposal] = [proposal_model_to_proposal(pm) for pm in proposal_models]

    # 1) build hourly buckets
    buckets: list[list[Proposal]] = [[] for _ in range(24)]
    for bucket_hour in range(24):
        for p in proposals:
            # Check if proposal can run in this hour
            lst_start_hour = p.lst_start_time.hour
            lst_end_hour = p.lst_start_end_time.hour
            
            if lst_start_hour <= bucket_hour < lst_end_hour:
                buckets[bucket_hour].append(p)
    # Remove duplicates in buckets
    for i in range(len(buckets)):
        buckets[i] = list(set(buckets[i]))

    scheduled: list[Proposal] = []
    num_days: int = (end_date - start_date).days + 1

    # 2) per-day scheduling
    for d in range(num_days):
        day = start_date + timedelta(days=d)

        # gather candidates from all buckets that *can run* on this day
        daily_candidates = []
        next_hour = 0
        for i, bucket in enumerate(buckets):
            if i < next_hour:
                continue
            if bucket:
                p = random.choice(bucket)
                daily_candidates.append(p)
                next_hour = i + (p.simulated_duration // 3600) + 1

        print(f"[Day {d+1}/{num_days}] {day.isoformat()} - candidates: {len(daily_candidates)}")

        if not daily_candidates:
            continue

        # write the GA globals (GA reads these internally)
        update_global_vars(start_date=day, end_date=day + timedelta(days=1), proposals=[p.to_dict() for p in daily_candidates])
        print(" -> update_global_vars wrote", len(daily_candidates), "proposals for GA")

        # run GA (GA reads globals)
        ga: Genetic_Algorithm = Genetic_Algorithm(num_of_individuals=10, num_of_generations=100)
        best: Individual = ga.get_best_fit_individual()

        today_sched: list[Proposal] = [p for p in best.schedules if p.scheduled_start_datetime is not None]
        print(f" -> GA scheduled {len(today_sched)} proposals today")

        scheduled.extend(today_sched)

        # remove scheduled proposals from future buckets
        for p in today_sched:
            for bucket in buckets:
                if p in bucket:
                    bucket.remove(p)

    # 3) final refinement with uniqueness by (id, proposal_id)
    final_dict = {(p.id, p.proposal_id): p for p in scheduled}
    for p in proposals:
        key = (p.id, p.proposal_id)
        if key not in final_dict:
            final_dict[key] = p
    final_list = list(final_dict.values())

    # final GA over entire range
    if final_list:
        update_global_vars(start_date=start_date, end_date=end_date, proposals=[p.to_dict() for p in final_list])
        ga_final = Genetic_Algorithm(num_of_individuals=10, num_of_generations=1000, initial_individuals=[Individual(schedules=list(scheduled))])
        final_schedules = ga_final.get_best_fit_individual().schedules
    else:
        final_schedules = final_list

    # 4) convert to ProposalModel list and return TimetableModel
    final_models = [proposal_to_proposal_model(p) for p in final_schedules]

    return TimetableModel(
        id=timetable_id,
        name=timetable_name,
        start_date=start_date.strftime("%Y-%m-%d"),
        end_date=end_date.strftime("%Y-%m-%d"),
        proposals=final_models
    )

def regenerate_timetable(timetable: TimetableModel) -> TimetableModel:
    """Regenerates a timetable using a genetic algorithm based on the provided timetable model.

    Args:
        timetable (TimetableModel): The timetable model that contains the details for regeneration, including ID, name, start date, end date, and proposals.

    Returns:
        TimetableModel: An instance of TimetableModel containing the regenerated timetable data.
    """
    regenerated_timetable: TimetableModel = generate_timetable(timetable.id, timetable.name, date.fromisoformat(timetable.start_date), date.fromisoformat(timetable.end_date), timetable.proposals)
    return regenerated_timetable