"""Dixon-Coles fit, parameter names, and fixture probabilities."""

import math
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from app.config import CompetitionSettings
from app.predictions.base import (
    FRAME_COLUMNS,
    fair_odd,
    fair_odds,
    model_float,
    parse_parameters,
)
from app.predictions.dixon_coles import (
    DixonColesGoalModel,
    DixonColesModel,
    FitFailedError,
    NoFinishedMatchesError,
    match_weights,
    training_hash,
)


@pytest.fixture(scope="module")
def fitted_model(
    stored_frame: pd.DataFrame,
    premier_league: CompetitionSettings,
) -> DixonColesModel:
    model = DixonColesModel()
    model.fit(stored_frame, xi=premier_league.xi)
    return model


def test_adr_0001_spaced_parameter_names() -> None:
    """ADR-0001. Split attack_ and defence_ on the first underscore."""
    parsed = parse_parameters(
        {
            "attack_Man City": np.float64(1.25),
            "defence_Man City": np.float64(-0.5),
            "attack_Nottingham Forest": np.float64(0.8),
            "defence_Nottingham Forest": np.float64(-0.2),
            "home_advantage": np.float64(0.3),
            "rho": np.float64(-0.05),
        }
    )
    city = parsed.club("Man City")
    forest = parsed.club("Nottingham Forest")
    assert city.name == "Man City"
    assert city.attack == pytest.approx(1.25)
    assert type(city.attack) is float
    assert city.defence == pytest.approx(-0.5)
    assert type(city.defence) is float
    assert forest.name == "Nottingham Forest"
    assert forest.attack == pytest.approx(0.8)
    assert parsed.home_advantage == pytest.approx(0.3)
    assert type(parsed.home_advantage) is float
    assert parsed.rho == pytest.approx(-0.05)
    assert type(parsed.rho) is float


def test_adr_0001_model_float_casts_numpy_scalars() -> None:
    """ADR-0001. NumPy model scalars are cast to float in one place."""
    assert type(model_float(np.float64(0.25))) is float
    assert model_float(np.float64(0.25)) == pytest.approx(0.25)
    assert type(model_float(np.array([1.5]))) is float
    assert model_float(np.array([1.5])) == pytest.approx(1.5)


def test_adr_0001_fit_uses_gradient_and_minimizer_options(
    stored_frame: pd.DataFrame,
    premier_league: CompetitionSettings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """ADR-0001. Fit with use_gradient and the stated minimizer options."""
    captured: dict[str, object] = {}
    original = DixonColesGoalModel.fit

    def spy(
        this: DixonColesGoalModel,
        minimizer_options: dict[str, object] | None = None,
        use_gradient: bool = True,
    ) -> None:
        captured["options"] = minimizer_options
        captured["use_gradient"] = use_gradient
        original(
            this,
            minimizer_options=minimizer_options,
            use_gradient=use_gradient,
        )

    monkeypatch.setattr(DixonColesGoalModel, "fit", spy)
    DixonColesModel().fit(stored_frame, xi=premier_league.xi)
    assert captured["use_gradient"] is True
    assert captured["options"] == {
        "maxiter": 3000,
        "gtol": 1e-8,
        "ftol": 1e-9,
        "disp": False,
    }


def test_adr_0001_fitted_parameters_keep_spaced_names(
    fitted_model: DixonColesModel,
) -> None:
    """ADR-0001. A fitted attack_Man City parameter stays Man City."""
    city = fitted_model.parameters().club("Man City")
    assert city.name == "Man City"
    assert type(city.attack) is float
    assert type(city.defence) is float


def test_nfr_acc_prd_001_fair_odd_is_the_reciprocal() -> None:
    """NFR-ACC-PRD-001. Each fair odd is 1 divided by the probability."""
    for probability in (0.2, 0.5, 0.6343621791727205):
        odd = fair_odd(probability)
        assert type(odd) is float
        assert odd == pytest.approx(1 / probability, abs=1e-12)


def test_stored_frame_probabilities_sum_to_one(
    fitted_model: DixonColesModel,
) -> None:
    """NFR-ACC-PRD-002. A real fit on a stored frame sums to 1.

    NFR-ACC-PRD-001. Each fair odd on that fit is 1 divided by the probability.
    """
    prediction = fitted_model.predict_fixture("Man City", "Arsenal")
    with_default_grid = fitted_model.predict_fixture(
        "Man City",
        "Arsenal",
        max_goals=10,
    )
    assert prediction == with_default_grid
    for probability in (prediction.home_win, prediction.draw, prediction.away_win):
        assert type(probability) is float
    total = prediction.home_win + prediction.draw + prediction.away_win
    assert total == pytest.approx(1.0, abs=1e-9)
    odds = fair_odds(prediction)
    assert type(odds.home_win) is float
    assert odds.home_win == pytest.approx(1 / prediction.home_win, abs=1e-12)
    assert odds.draw == pytest.approx(1 / prediction.draw, abs=1e-12)
    assert odds.away_win == pytest.approx(1 / prediction.away_win, abs=1e-12)
    assert type(prediction.expected_home_goals) is float
    assert type(prediction.expected_away_goals) is float


def test_nfr_acc_fit_001_weight_is_exponential_decay() -> None:
    """NFR-ACC-FIT-001. The weight of a match is exp(-0.001 × days since that match).

    FR-FIT-MDL-002. A more recent match weighs more than an older match.
    Days are counted from the latest match in the frame.
    """
    older = date(2024, 8, 1)
    newer = date(2024, 8, 11)
    weights = match_weights((older, newer), xi=0.001)
    assert weights[1] == pytest.approx(1.0)
    assert weights[0] == pytest.approx(math.exp(-0.001 * 10))
    assert weights[1] > weights[0]


def test_fitted_weights_follow_the_decay(
    fitted_model: DixonColesModel,
    stored_frame: pd.DataFrame,
    premier_league: CompetitionSettings,
) -> None:
    """NFR-ACC-FIT-001. The fit uses exp(-xi × days since the latest match)."""
    assert premier_league.xi == 0.001
    dates = [value for value in stored_frame["match_date"].tolist()]
    latest = max(dates)
    assert len(fitted_model.weights) == len(dates)
    for day, weight in zip(dates, fitted_model.weights, strict=True):
        expected = math.exp(-premier_league.xi * (latest - day).days)
        assert weight == pytest.approx(expected)
    assert fitted_model.weights[-1] > fitted_model.weights[0]


def test_save_and_load_round_trip(
    fitted_model: DixonColesModel,
    tmp_path: Path,
) -> None:
    """ADR-0001. A loaded model returns the parameters and price that were saved."""
    original = fitted_model.predict_fixture("Man City", "Arsenal")
    path = tmp_path / "dixon-coles.pkl"
    fitted_model.save(path)
    loaded = DixonColesModel.load(path)
    assert loaded.parameters() == fitted_model.parameters()
    assert loaded.predict_fixture("Man City", "Arsenal") == original
    assert loaded.log_likelihood == pytest.approx(fitted_model.log_likelihood)
    assert loaded.aic == pytest.approx(fitted_model.aic)


def test_identical_frames_share_a_training_hash(stored_frame: pd.DataFrame) -> None:
    """Identical matches share a training hash, in any row order."""
    shuffled = stored_frame.sample(frac=1, random_state=1)
    assert training_hash(shuffled) == training_hash(stored_frame)
    changed = stored_frame.copy()
    changed.loc[0, "goals_home"] = int(changed.loc[0, "goals_home"]) + 1
    assert training_hash(changed) != training_hash(stored_frame)


def test_fr_fit_mdl_007_empty_frame_is_not_fitted() -> None:
    """FR-FIT-MDL-007. An empty frame is refused before a model is fitted."""
    frame = pd.DataFrame(columns=list(FRAME_COLUMNS))
    with pytest.raises(NoFinishedMatchesError):
        DixonColesModel().fit(frame, xi=0.001)


def test_invalid_scores_fail_the_fit(stored_frame: pd.DataFrame) -> None:
    """A fit that the library rejects raises FitFailedError."""
    broken = stored_frame.copy()
    broken.loc[0, "goals_home"] = -1
    with pytest.raises(FitFailedError):
        DixonColesModel().fit(broken, xi=0.001)


def test_parse_parameters_requires_attack_and_defence() -> None:
    """A club key with no matching defence is not a rating."""
    with pytest.raises(ValueError):
        parse_parameters(
            {
                "attack_Man City": 1.0,
                "home_advantage": 0.2,
                "rho": -0.1,
            }
        )


def test_parse_parameters_rejects_an_unknown_key() -> None:
    """Parameter names stay attack_, defence_, home_advantage, and rho."""
    with pytest.raises(ValueError):
        parse_parameters(
            {
                "attack_Arsenal": 1.0,
                "defence_Arsenal": -1.0,
                "home_advantage": 0.2,
                "rho": -0.1,
                "dispersion": 0.4,
            }
        )
