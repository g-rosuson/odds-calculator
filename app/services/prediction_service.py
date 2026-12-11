"""Price a fixture from published ratings."""


class ModelUnavailableError(Exception):
    """No current ratings are published."""


def price_published_fixture(
    home_team_id: int,
    away_team_id: int,
    competition_id: int,
    season_id: int,
    max_goals: int | None,
) -> None:
    """Refuse a price when no current ratings exist."""
    # TODO(TKT-PREDICTIONS-001): load the current artifact and apply the gates.
    raise ModelUnavailableError("No published ratings are available.")
