# CivicPulse release candidate

This package is a deployable hackathon demonstration prototype. It includes a FastAPI backend, a responsive single-page web interface, a SQLite persistence layer, seeded illustrative ward data, and a Render Docker Blueprint.

## Verified locally

The release was smoke-tested with an isolated SQLite database. The following returned HTTP 200: `/`, `/api/health`, `/api/overview`, `/api/sites`, `/api/complaints`, `/api/inspections`, `/api/resolutions`, `/api/evaluation`, and `/docs`. POST smoke tests for `/api/plan`, `/api/complaints`, `/api/inspections`, and `/api/resolutions` also returned HTTP 200.

## Scope and honest limitations

- Seed records are simulated/illustrative and are not official municipal data.
- Need–Voice scoring is a transparent weighted heuristic, not a validated predictive model.
- Duplicate matching is a conservative same-category/150-metre candidate rule; it does not perform semantic matching or a full human merge/split workflow.
- Inspection planning is a greedy, explainable shortlist with a ward-diversity first pass; it is not an optimal vehicle-routing solver.
- Evaluation uses recorded confirmed field outcomes. It must not be used to claim measured superiority when ground truth is insufficient.
- Dataset import currently supports CSV with a set of common column aliases. XLSX/JSON import, live municipal APIs, external database connectors, authentication/roles, and file attachments are not implemented.
- Map tiles and chart libraries are loaded from public CDNs; an internet connection is required for those assets.
- The included Render blueprint uses a paid service and persistent disk. Review current Render pricing before deployment.

Do not describe this prototype as a live municipal system or claim unsupported integrations. Demonstrate the working workflows and clearly label simulated data.
