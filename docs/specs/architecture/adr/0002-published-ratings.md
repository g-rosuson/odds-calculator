# ADR-0002 — Publish one artifact, and keep as-of fits temporary

Status: accepted

## Context

Training uses every finished match in the configured seasons ([FR-FIT-MDL-001](../../requirements/fr/model/fit.md)). Callers also ask for a price as of a past date ([FR-PRD-ASO-001](../../requirements/fr/predictions/as-of.md)). That date-specific fit must leave the saved ratings in place ([FR-PRD-ASO-002](../../requirements/fr/predictions/as-of.md)). The service has to start when no ratings exist yet ([FR-PRD-FIX-012](../../requirements/fr/predictions/fixture.md)).

## Decision

Save the fitted model to `{artifact_dir}/dixon-coles-v1-{training_hash}.pkl` before changing the database. `artifact_dir` comes from `ARTIFACT_DIR`, default `data/models`. `model_version` is `dixon-coles-v1` ([NFR-ACC-FIT-004](../../requirements/nfr/accuracy/model.md)).

Then one transaction supersedes the previous artifact for that competition and version, inserts the new `ModelArtifact`, and inserts one `TeamRating` per club. `matches_played` counts fitted matches that include the club ([FR-FIT-MDL-004](../../requirements/fr/model/fit.md)). Home advantage, rho, xi, log likelihood, and AIC are stored on the artifact when the fit provides them ([FR-FIT-MDL-005](../../requirements/fr/model/fit.md), [FR-FIT-MDL-006](../../requirements/fr/model/fit.md)).

One current artifact exists per competition and version. A later successful fit replaces it ([FR-FIT-MDL-003](../../requirements/fr/model/fit.md)).

An `as_of` request fits a temporary model on stored matches with `match_date` before that calendar date. It does not write the pickle over the published file and does not supersede the current artifact ([NFR-REL-FIT-003](../../requirements/nfr/reliability/ratings.md)).

On each price request that uses published ratings, reload the pickle when the current artifact id has changed ([NFR-REL-API-002](../../requirements/nfr/reliability/service.md)). The process starts and serves traffic when no current artifact exists; those requests return HTTP 503 `model_unavailable` ([HTTP-PRD-FIX-008](../http/predictions/fixture.md)).

## Consequences

Readers of the current artifact never see a half-published fit: the file is written first, and the database row becomes current only when the transaction commits. A failed as-of fit returns HTTP 500 and leaves the published file in place ([HTTP-PRD-ASO-003](../http/predictions/as-of.md)). A price without `as_of` cannot be served until import or recalculate has published an artifact.
