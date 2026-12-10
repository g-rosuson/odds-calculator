# ADR-0001 — Price fixtures with penaltyblog Dixon-Coles

Status: accepted

## Context

The service prices a Premier League fixture from finished scores. Callers need each club's attack and defence, expected goals, and the probabilities of a home win, a draw, and an away win. Fair odds are the reciprocal of those probabilities ([FR-PRD-FIX-005](../../requirements/fr/predictions/fixture.md), [NFR-ACC-PRD-001](../../requirements/nfr/accuracy/model.md)).

## Decision

Fit and predict with `penaltyblog.models.DixonColesGoalModel`.

Time weights come from `penaltyblog.models.dixon_coles_weights` on the match dates, with `xi = 0.001` ([NFR-ACC-FIT-001](../../requirements/nfr/accuracy/model.md)). The weight of a match is `exp(-xi * days_since_match)`.

Fit with `use_gradient=True` and minimizer options `maxiter` 3000, `gtol` 1e-8, `ftol` 1e-9, and `disp` false.

`get_params()` keys are `attack_<name>`, `defence_<name>`, `home_advantage`, and `rho`. Split each club key on the first underscore, so `attack_Man City` stays `Man City`. Pass those names to `predict`.

Read `home_goal_expectation`, `away_goal_expectation`, `home_win`, `draw`, and `away_win` from `predict(home, away, max_goals, normalize=True)`. Cast NumPy scalars to `float`. The default `max_goals` is 10 ([NFR-ACC-FIT-002](../../requirements/nfr/accuracy/model.md)).

The prediction module exposes `predict_fixture(home_name, away_name, max_goals)` and the fit, save, and load operations. The HTTP route calls the prediction service. The service calls this module.

## Consequences

Club names that contain spaces stay intact. Fair odds are computed outside the library as `1 / probability`. A fit that fails does not publish ratings ([FR-FIT-MDL-007](../../requirements/fr/model/fit.md), [NFR-REL-FIT-002](../../requirements/nfr/reliability/ratings.md)). Date-specific failure is HTTP 500 `internal_error` ([HTTP-PRD-ASO-003](../http/predictions/as-of.md)).
