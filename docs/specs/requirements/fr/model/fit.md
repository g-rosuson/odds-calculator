# Fit

Estimate attack and defence from finished matches and publish one current set of ratings.

- **FR-FIT-MDL-001** — The system shall estimate attack and defence for each club from every finished match in the configured seasons.
- **FR-FIT-MDL-002** — The system shall give a more recent match a higher weight than an older match when estimating those ratings.
- **FR-FIT-MDL-003** — The system shall publish one current set of ratings for the competition. A successful fit shall replace the previously published set.
- **FR-FIT-MDL-004** — The system shall record, for each club, how many fitted matches include that club.
- **FR-FIT-MDL-005** — The system shall retain the home advantage and rho with the published ratings.
- **FR-FIT-MDL-006** — When the fit reports a log likelihood or an AIC, the system shall retain that value with the published ratings.
- **FR-FIT-MDL-007** — The system shall refuse to publish ratings when there are no finished matches.
