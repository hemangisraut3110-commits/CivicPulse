# CivicPulse Pro — runnable hackathon prototype

CivicPulse is an evidence-led civic inspection decision-support prototype. It separates independent signals of possible civic need from reporting visibility, creates explainable location evidence cards, supports report intake and conservative duplicate-candidate linking, builds a budgeted inspection shortlist, records field verification and resolution updates, and compares a CivicPulse shortlist with a complaint-visibility baseline.

## Run on Windows
1. Install Python 3.10+.
2. Extract this ZIP to a folder such as `C:\CivicPulse_Pro`.
3. Open PowerShell in that folder.
4. Run:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
uvicorn backend.main:app --reload
```

5. Open `http://127.0.0.1:8000` in Chrome. API documentation: `http://127.0.0.1:8000/docs`.

## Demo walkthrough
1. Command Centre — review the seeded illustrative locations.
2. Geospatial Explorer — select map markers and inspect location details.
3. Need–Voice Engine — open an Evidence Card and explain independent evidence vs reporting visibility.
4. Incident Intelligence — submit two nearby reports with the same category to demonstrate duplicate-candidate linking while preserving both reports.
5. Inspection Studio — change the visit budget and generate a shortlist.
6. Field Operations — record CONFIRMED / NOT_FOUND / RE_INSPECT outcomes.
7. Resolution Centre — assign a department and update status.
8. Silent-Ward Lab — compare same-budget shortlists and explain that outcome metrics require verified field observations.
9. Data Workspace — import the included `data/ward_data.csv` or another CSV using the canonical data contract.

## Important boundaries
- The included eight-location dataset is illustrative/simulated. Do not present it as verified municipal data.
- Need–Voice scoring is a transparent weighted prototype model, not a validated statistical model or AI prediction.
- Duplicate detection is a category + 150-metre candidate rule, not semantic deduplication. It preserves all source reports.
- Inspection planning uses an explainable greedy heuristic with a ward-diversity first pass. It is not guaranteed optimal and is not a road-network route optimiser.
- Evaluation uses only recorded confirmed field outcomes. Do not claim improved performance when verified outcomes are insufficient.
- CSV import is implemented. XLSX/JSON, live government APIs, external database connectors, user authentication, role-based access, file attachments, production deployment and authoritative ward polygons are not included.
- The basemap and fonts use public internet-hosted resources. An internet connection is needed for those visual assets.

## Data contract
`site_id, ward, issue_type, asset_condition, service_signal, field_history, independent_signal, report_volume, channel_reach, report_quality, severity, travel_cost, latitude, longitude`

Scoring fields use 0–100. Latitude/longitude must be valid geographic coordinates. The app uses SQLite and creates `civicpulse.db` on first run.

## Public deployment (Render)

This repository includes a `Dockerfile` and `render.yaml` for a persistent-disk Render deployment. The blueprint uses a paid persistent disk so the SQLite database survives service restarts and redeploys. The local demo continues to use `civicpulse.db` in the project folder.

1. Push this project to a **public GitHub repository** (exclude `.venv`, `civicpulse.db`, secrets and local files).
2. Sign in to Render and choose **New → Blueprint**.
3. Connect GitHub, select the CivicPulse repository, and deploy the `render.yaml` blueprint.
4. Wait for the service health check at `/api/health` to pass.
5. Open the HTTPS URL assigned by Render and test the main workflows in a private/incognito browser window.

The included Render configuration uses a Starter web service and a 1 GB persistent disk; hosting charges may apply. Do not use a free ephemeral filesystem for the submission demo if you need complaint and inspection records to persist.

Before sharing the public link, verify that the deployed service is healthy and that complaint submission, inspection recording, resolution updates and data import work on the hosted instance. Do not share a deployment URL until Render reports the deployment as live.
