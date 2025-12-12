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
    proposals: list[Proposal] = [
        proposal_model_to_proposal(pm) for pm in proposal_models
    ]

    num_days = (end_date - start_date).days + 1
    scheduled: list[Proposal] = []
    scheduled_ids = set()

    # 1) Daily schdule
    for d in range(num_days):
        day = start_date + timedelta(days=d)

        # daily list (no duplicates, no overlaps)
        daily_candidates: list[Proposal] = []
        current_hour = 0

        # sort proposals so behavior is consistent
        unscheduled = [p for p in proposals if p.id not in scheduled_ids]
        unscheduled.sort(key=lambda p: p.simulated_duration)

        for p in unscheduled:
            duration_hours = max(1, p.simulated_duration // 3600)

            if current_hour + duration_hours > 24:
                # cannot fit into this day's remaining time
                continue

            # place this proposal
            daily_candidates.append(p)
            scheduled_ids.add(p.id)
            current_hour += duration_hours

        print(f"[Day {d+1}/{num_days}] picked {len(daily_candidates)} proposals.")

        if not daily_candidates:
            continue

        # ---------------------------
        # Run GA for this day only
        # ---------------------------
        update_global_vars(
            start_date=day,
            end_date=day + timedelta(days=1),
            proposals=[p.to_dict() for p in daily_candidates]
        )

        ga = Genetic_Algorithm(num_of_individuals=10, num_of_generations=80)
        best = ga.get_best_fit_individual()

        today_sched = [
            p for p in best.schedules
            if p.scheduled_start_datetime is not None
        ]

        scheduled.extend(today_sched)

    # 2) Now merge daily schdules, and re run the GA
     

    # Convert back to ProposalModel list
    final_models = [proposal_to_proposal_model(p) for p in scheduled]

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