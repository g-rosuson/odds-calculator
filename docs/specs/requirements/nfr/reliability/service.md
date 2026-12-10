# Service reliability

How the pricing service behaves when ratings are missing or have just been published. Functional refusal is under `fr/predictions/fixture.md`.

- **NFR-REL-API-001** — The service shall start and accept price requests when no ratings have been published.
- **NFR-REL-API-002** — A price request that uses published ratings shall observe a newly published set without a process restart.
