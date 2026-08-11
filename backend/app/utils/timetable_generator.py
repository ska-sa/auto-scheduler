from datetime import date, datetime, timezone
from ..models.proposal import Proposal
from ..models.proposal_model import ProposalModel
from ..models.timetable_model import TimetableModel
from ..models.unavailable_time_model import UnavailableTimeModel
from ..utils.conversion import unavailable_time_model_to_unavailable_time
from ..ga.main import Individual, Timetable, Genetic_Algorithm
from katmlutils.utils import parse_time, update_global_vars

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
        scheduled_start_datetime=None if proposal_model.scheduled_start_datetime == "" else _parse_utc_datetime(proposal_model.scheduled_start_datetime),
        build_time=int(proposal_model.build_time),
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
        scheduled_start_datetime=_format_utc_datetime(proposal.scheduled_start_datetime) if proposal.scheduled_start_datetime else "",
        build_time=str(proposal.build_time)
    )


def _parse_utc_datetime(value: str) -> datetime:
    """Parse persisted API datetimes into the scheduler's naive-UTC representation."""
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is not None:
        return parsed.astimezone(timezone.utc).replace(tzinfo=None)
    return parsed


def _format_utc_datetime(value: datetime) -> str:
    """Serialize an internal naive-UTC scheduler datetime as an explicit UTC value."""
    return value.replace(tzinfo=timezone.utc).isoformat().replace("+00:00", "Z")

def generate_timetable(timetable_id: int, timetable_name: str, start_date: date, end_date: date, proposal_models: list[ProposalModel], unavailable_times: list[UnavailableTimeModel]) -> TimetableModel:
    """Generates a timetable using a genetic algorithm based on the provided timetable model.

    Args:
        timetable_id (int): The unique identifier for the generated timetable.
        timetable_name (str): The name of the generated timetable.
        start_date (date): The start date of the timetable.
        end_date (date): The end date of the timetable.
        unavailable_times (list[UnavailableTimeModel]): A list of unavailable time periods.
        proposal_models (list[ProposalModel]): A list of proposal models to be considered in the timetable generation.

    Returns:
        TimetableModel: An instance of TimetableModel containing the generated timetable data.
    """
    proposals: list[Proposal] = []
    for p_model in proposal_models:
        try:
            p = proposal_model_to_proposal(p_model)
            proposals.append(p)
        except Exception as e:
            print(f"Error parsing proposal ID {p_model.id}: {e}")

    # TODO: Remove this function by passing data to the GA directly instead of using global variables
    update_global_vars(start_date=start_date, end_date=end_date, proposals=[p.to_dict() for p in proposals])
    # A rerun must rebuild the timetable. Keeping prior placements seeds the GA
    # with intervals that were never revalidated against the current flight list.
    ga = Genetic_Algorithm(num_of_individuals=10, num_of_generations=250, unavailable_times=list(map(unavailable_time_model_to_unavailable_time, unavailable_times)))
    best_fit_individual: Individual = ga.run()

    best_timetable = Timetable(schedules=best_fit_individual.schedules)

    scheduled_proposals_models: list[ProposalModel] = []
    for s in best_timetable.schedules:
        scheduled_proposals_models.append(proposal_to_proposal_model(s))

    generated_timetable: TimetableModel = TimetableModel(id=timetable_id, name=timetable_name, start_date=start_date.strftime("%Y-%m-%d"), end_date=end_date.strftime("%Y-%m-%d"), proposals=scheduled_proposals_models, unavailable_times=unavailable_times)

    return generated_timetable

def regenerate_timetable(timetable: TimetableModel) -> TimetableModel:
    """Regenerates a timetable using a genetic algorithm based on the provided timetable model.

    Args:
        timetable (TimetableModel): The timetable model that contains the details for regeneration, including ID, name, start date, end date, and proposals.

    Returns:
        TimetableModel: An instance of TimetableModel containing the regenerated timetable data.
    """
    regenerated_timetable: TimetableModel = generate_timetable(timetable.id, timetable.name, date.fromisoformat(timetable.start_date), date.fromisoformat(timetable.end_date), timetable.proposals, timetable.unavailable_times)
    return regenerated_timetable
