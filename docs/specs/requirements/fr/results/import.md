# Score import

Collect finished scores for the configured competition and seasons, then fit ratings when the collected scores require it.

- **FR-RES-IMP-001** — The system shall collect finished scores for each season named in the competition configuration.
- **FR-RES-IMP-002** — The system shall retain a match only when both the home score and the away score are present.
- **FR-RES-IMP-003** — When the finished scores for a season are the same as the scores already held, the system shall leave that season's matches unchanged.
- **FR-RES-IMP-004** — When the finished scores for a season differ from the scores already held, the system shall update that season's matches to the new scores and shall recognise each club by its name.
- **FR-RES-IMP-005** — When the scores for one season cannot be downloaded, the system shall record the failure and shall continue collecting the remaining seasons.
- **FR-RES-IMP-006** — After collection, the system shall fit ratings when any season's scores changed, or when no current ratings exist ([FR-FIT-MDL-001](../model/fit.md)).
- **FR-RES-IMP-007** — The import command shall complete successfully when it finishes with current ratings.
- **FR-RES-IMP-008** — The import command shall fail when there are no finished matches to fit, or when the fit fails, and shall leave any previously published ratings in place.
