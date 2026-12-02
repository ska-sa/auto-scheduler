import logging
from datetime import date

from ..models.proposal import Proposal
from ..models.proposal_model import ProposalModel
from ..models.timetable_model import CreateTimetableModel, TimetableModel
from ..utils.conversion import (
    unavailable_time_model_to_unavailable_time, 
    parse_utc_datetime,
    format_utc_datetime,
    parse_duration_seconds,
)
from ..ga.main import Individual, Timetable, Genetic_Algorithm
from katmlutils.utils import parse_time, update_global_vars

logger = logging.getLogger(__name__)


def proposal_model_to_proposal(proposal_model: ProposalModel) -> Proposal:
    """Converts a ProposalModel instance to a Proposal instance."""
    parse_duration_seconds(proposal_model.simulated_duration)
    return Proposal(
        id=int(proposal_model.id),
        description=proposal_model.description,
        proposal_id=proposal_model.proposal_id,
        owner_email=proposal_model.owner_email,
        instrument_product=proposal_model.instrument_product,
        instrument_integration_time=float(proposal_model.instrument_integration_time),
        instrument_band=proposal_model.instrument_band,
        instrument_pool_resources=proposal_model.instrument_pool_resources,
        instrument_center_freq=proposal_model.instrument_center_freq,
        lst_start_time=parse_time(proposal_model.lst_start),
        lst_start_end_time=parse_time(proposal_model.lst_start_end),
        simulated_duration=int(proposal_model.simulated_duration),
        night_obs=proposal_model.night_obs.lower() == "yes",
        avoid_sunrise_sunset=proposal_model.avoid_sunrise_sunset.lower() == "yes",
        minimum_antennas = int(proposal_model.minimum_antennas) if str(proposal_model.minimum_antennas).isdigit() else 58,
        general_comments=proposal_model.general_comments,
        preferred_dates_start_date=[date.fromisoformat(d) for d in proposal_model.preferred_dates_start_date],
        preferred_dates_end_date=[date.fromisoformat(d) for d in proposal_model.preferred_dates_end_date],
        scheduled_start_datetime=None if proposal_model.scheduled_start_datetime == "" else parse_utc_datetime(proposal_model.scheduled_start_datetime),
        build_time=int(proposal_model.build_time),
        phase_up_time=proposal_model.phase_up_time,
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
        instrument_center_freq=proposal.instrument_center_freq,
        lst_start=proposal.lst_start_time.strftime("%H:%M"),
        lst_start_end=proposal.lst_start_end_time.strftime("%H:%M"),
        simulated_duration=str(proposal.simulated_duration),
        night_obs="yes" if proposal.night_obs else "no",
        avoid_sunrise_sunset="yes" if proposal.avoid_sunrise_sunset else "no",
        minimum_antennas=str(proposal.minimum_antennas),
        general_comments=proposal.general_comments,
        preferred_dates_start_date=[d.isoformat() for d in proposal.preferred_dates_start_date],
        preferred_dates_end_date=[d.isoformat() for d in proposal.preferred_dates_end_date],
        scheduled_start_datetime=format_utc_datetime(proposal.scheduled_start_datetime) if proposal.scheduled_start_datetime else "",
        build_time=str(proposal.build_time),
        phase_up_time=proposal.phase_up_time,
    )

def generate_timetable(
    timetable_id: int,
    timetable_name: str,
    create_timetable: CreateTimetableModel,
    current_time: str = "",
) -> TimetableModel:
    """Generate a timetable and record excluded observations in its info field.

    Args:
        timetable_id (int): The unique identifier for the generated timetable.
        timetable_name (str): The name of the generated timetable.
        create_timetable (CreateTimetableModel): The timetable input and visibility settings.
        current_time (str): The time the timetable was generated.

    Returns:
        TimetableModel: The generated timetable.

    Raises:
        ValueError: If every observation fails conversion.
    """
    proposals: list[Proposal] = []
    warnings: list[str] = []
    for p_model in create_timetable.proposals:
        try:
            p = proposal_model_to_proposal(p_model)
            proposals.append(p)
        except (ValueError, TypeError, OverflowError) as exc:
            message = f"Excluded observation {p_model.id} ({p_model.proposal_id}): {exc}"
            logger.warning(message)
            warnings.append(message)

    if not proposals and warnings:
        raise ValueError("No valid observations remain. " + "\n".join(warnings))

    # TODO: Remove this function by passing data to the GA directly instead of using global variables
    start_date = date.fromisoformat(create_timetable.start_date)
    end_date = date.fromisoformat(create_timetable.end_date)
    update_global_vars(start_date=start_date, end_date=end_date, proposals=[p.to_dict() for p in proposals])
    # A rerun must rebuild the timetable. Keeping prior placements seeds the GA
    # with intervals that were never revalidated against the current flight list.
    ga = Genetic_Algorithm(num_of_individuals=10, num_of_generations=250, unavailable_times=list(map(unavailable_time_model_to_unavailable_time, create_timetable.unavailable_times)))
    best_fit_individual: Individual = ga.run()

    best_timetable = Timetable(schedules=best_fit_individual.schedules)

    scheduled_proposals_models: list[ProposalModel] = []
    for s in best_timetable.schedules:
        scheduled_proposals_models.append(proposal_to_proposal_model(s))

    generated_timetable = TimetableModel(
        id=timetable_id,
        name=timetable_name,
        start_date=create_timetable.start_date,
        end_date=create_timetable.end_date,
        is_public=create_timetable.is_public,
        proposals=scheduled_proposals_models,
        unavailable_times=create_timetable.unavailable_times,
        scheduling_method=create_timetable.scheduling_method,
        created_by=create_timetable.created_by,
        source=create_timetable.source,
        date_created=create_timetable.date_created,
        date_modified=current_time,
        info="\n".join(warnings),
    )

    return generated_timetable

def regenerate_timetable(timetable: TimetableModel) -> TimetableModel:
    """Regenerates a timetable using a genetic algorithm based on the provided timetable model.

    Args:
        timetable (TimetableModel): The timetable model that contains the details for regeneration, including ID, name, start date, end date, and proposals.

    Returns:
        TimetableModel: An instance of TimetableModel containing the regenerated timetable data.
    """
    regenerated_timetable = generate_timetable(
        timetable.id,
        timetable.name,
        timetable,
        timetable.date_created,
    )
    return regenerated_timetable
