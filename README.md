# WFI Capstone — FIFA World Cup Cloud ELT Pipeline

A cloud-native ELT (Extract, Load, Transform) pipeline built for **World Football Insights (WFI)**, a sports analytics company. The pipeline automatically extracts live FIFA World Cup match data from a public REST API, lands it in a cloud data lake, loads it into a cloud data warehouse, and transforms it into analytics-ready tables, fully orchestrated with Apache Airflow running in Docker.

![WFI Capstone Architecture](image/wfi_architecture.png)

---

## Business Context

WFI previously extracted football statistics manually from public sources, consolidating them into spreadsheets. A slow, error prone and non scalable process. This project replaces that manual workflow with an automated, cloud native ELT platform capable of:

- Extracting live match data from a REST API on a repeatable, scheduled basis
- Storing raw API responses durably in a cloud data lake
- Loading and transforming that data into structured, query-ready analytical tables
- Answering historical and in-progress World Cup performance questions via SQL

---

## Tech Stack

| Layer | Technology |
|---|---|
| Extraction | Python 3.14, `requests`, `python-dotenv` |
| Data Lake | Google Cloud Storage |
| Data Warehouse | Google BigQuery (raw → staging → gold layers) |
| Orchestration | Apache Airflow 3.2.2 (via Docker Compose) |
| Containerization | Docker Desktop, custom Dockerfile extending `apache/airflow:3.2.2` |
| Source Data | [football-data.org](https://www.football-data.org) REST API (v4) |
| Version Control | Git / GitHub |

---

## Architecture

```
Football API (football-data.org)
        |
        v
Python Extraction Script  (Airflow BashOperator)
        |
        v
Google Cloud Storage  (raw NDJSON landing zone)
        |
        v
BigQuery: raw_data       (autodetect schema, loaded via GCSToBigQueryOperator)
        |
        v
BigQuery: staging_data   (flattened, cleaned, human-readable round labels)
        |
        v
BigQuery: gold_data      (aggregated team performance / standings table)
        |
        v
Validation queries + analyst/researcher SQL access
```

The entire flow above is triggered by a single Airflow DAG (`wfi_capstone_pipeline`), rather than being run as separate manual steps.
![WFI Capstone Architecture](image/Orchestration.png)


---

## Repository Structure

```
.
├── config/
│   └── config.py                  # Centralized config, loads secrets from .env
├── dags/
│   └── wfi_capstone_dag.py        # Airflow DAG orchestrating the full pipeline
├── scripts/
│   ├── extract_football_data.py   # Calls the Football API, writes raw NDJSON
│   └── gcs_upload.py              # Uploads the NDJSON file to GCS
├── sql/
│   ├── staging_wc_matches.sql     # Raw -> staging transformation
│   └── wfi_gold.sql               # Staging -> gold aggregation (team standings)
├── docker-compose.yaml            # Official Airflow Compose file, customized
├── Dockerfile                     # Extends apache/airflow:3.2.2 with Google provider
├── requirements.txt               # Python dependencies
└── README.md
```

> **Note:** `.env`, `.gcp/` (GCP credentials), `data/` (local extraction output), and `logs/` (Airflow runtime logs) are intentionally excluded from version control via `.gitignore`, since they contain private informations/sensitive informations.

---

## The Pipeline (Airflow DAG: `wfi_capstone_pipeline`)

| Task | Operator | Purpose |
|---|---|---|
| `extract_matches` | `BashOperator` | Calls the Football API's Matches endpoint for the FIFA World Cup competition, writes results as NDJSON |
| `upload_to_gcs` | `BashOperator` | Uploads the NDJSON file to the `wfi-capstone-raw-data` GCS bucket |
| `load_raw_to_bigquery` | `GCSToBigQueryOperator` | Loads the GCS file into `raw_data.wc_matches`, with schema autodetection |
| `run_staging_sql` | `BigQueryInsertJobOperator` | Flattens nested fields, derives human-readable round labels (e.g. "Matchday 1", "Quarter Finals") |
| `run_gold_sql` | `BigQueryInsertJobOperator` | Aggregates match results into a team-level standings table (wins, draws, losses, goals, points) |

Tasks run in strict sequence (`extract_matches >> upload_to_gcs >> load_raw_to_bigquery >> run_staging_sql >> run_gold_sql`), with dynamic filenames passed between tasks via Airflow XCom.

![Successful DAG Run](image/dags_run.png)

---

## Data Model

**`raw_data.wc_matches`** : an untouched, schema-autodetected copy of the API response, one row per match, preserving nested structures (`homeTeam`, `awayTeam`, `score`, `referees`, etc.).

**`staging_data.wc_matches_staging`** :flattened columns (`match_id`, `home_team`, `away_team`, `home_score`, `away_score`, etc.), plus a derived `round_label` column that resolves the API's inconsistent `matchday`/`stage` fields into one clean label per match (e.g. group-stage matches show "Matchday 3"; knockout matches show "Quarter Finals").

**`gold_data.team_performance`** :one row per team: matches played, wins, draws, losses, goals for/against, goal difference, and points (standard 3/1/0 football scoring), ranked by points then goal difference.

---

## Data Quality & Validation

A set of validation queries were run against the pipeline's output to verify correctness beyond "the DAG completed successfully":

| Check | Result |
|---|---|
| Raw vs. staging row count match | ✅ Pass (104 = 104) |
| Null check on critical staging fields | ⚠️ 6 nulls in `home_team`/`away_team` This was expexted as the matches were yet to be played as of the time the project was completed.(TBD knockout-stage matchups not yet determined, e.g. Quarter Finals/Semi Finals/Final, all `status = TIMED`) |
| Duplicate `match_id` check | ✅ Pass (0 duplicates) |
| `matches_played = wins + draws + losses` (all 48 teams) | ✅ Pass |
| `goal_difference = goals_for - goals_against` | ✅ Pass |
| `points = (wins × 3) + draws` | ✅ Pass |
| No negative scores in staging | ✅ Pass |
| No negative values in gold layer | ✅ Pass |

![Sample Validation Query Result](image/sql_quries_qualitycheck_validations7.png)

---

## Running This Project Locally

### Prerequisites
- Python 3.10+
- Docker Desktop
- Google Cloud SDK (`gcloud`)
- A Google Cloud Platform project with billing enabled, and the Storage, BigQuery, and Composer APIs enabled
- A free API key from [football-data.org](https://www.football-data.org)

### Setup

```bash
# 1. Clone the repository
git clone https://github.com/Emmachi4life/wfi-capstone-world-cup-ELT-pipeline.git
cd wfi-capstone-world-cup-ELT-pipeline

# 2. Create your .env file (not tracked in Git)
# FOOTBALL_API_TOKEN=your_token_here
# FERNET_KEY=your_generated_fernet_key
# AIRFLOW_UID=50000

# 3. Authenticate with GCP and set up Application Default Credentials
gcloud init
gcloud auth application-default login

# 4. Copy your ADC credentials into the project (excluded from Git)
mkdir .gcp
cp "$APPDATA/gcloud/application_default_credentials.json" .gcp/gcp_adc.json

# 5. Install local Python dependencies (for running scripts outside Airflow, if desired)
pip install -r requirements.txt

# 6. Build and start the Airflow stack
docker compose up -d --build

# 7. Access the Airflow UI
# http://localhost:8080  (default credentials: airflow / airflow)
```

Once running, trigger the `wfi_capstone_pipeline` DAG from the Airflow UI to run the full pipeline end-to-end.

---

## Engineering Notes & Challenges Solved

This project involved debugging several real, non-obvious issues rather than following a frictionless tutorial path — documented here as evidence of the actual problem-solving involved:

- **Google Cloud client authentication inside Docker**: `google-cloud-storage`'s `Client()` requires Application Default Credentials, which live on the host machine, not inside containers by default. Resolved by mounting a copied ADC file into the container and setting `GOOGLE_APPLICATION_CREDENTIALS` and `GOOGLE_CLOUD_PROJECT` explicitly.
- **Airflow's separate connection system**: Airflow's Google provider operators (e.g. `GCSToBigQueryOperator`) do not use `GOOGLE_APPLICATION_CREDENTIALS` directly — they require an Airflow *Connection* object. Resolved by setting `AIRFLOW_CONN_GOOGLE_CLOUD_DEFAULT='google-cloud-platform://'`, which tells Airflow to fall back to Application Default Credentials.
- **Jinja template resolution for external SQL files**: Using `{% include %}` to load `.sql` files into `BigQueryInsertJobOperator` required explicitly setting `template_searchpath` on the DAG, and referencing files by relative filename rather than absolute path.
- **BigQuery job-type operator selection**: Initially considered using `BigQueryInsertJobOperator` for the raw GCS-to-BigQuery load step, but switched to the purpose-built `GCSToBigQueryOperator` after identifying a documented Airflow issue affecting non-query job configurations in `BigQueryInsertJobOperator`.

---

## Business Insights

Using the gold and staging layers, the pipeline answers key analytical
questions about the tournament (reflects the tournament's in-progress
state at time of pipeline run; as of the time of this project, some knockout matches remain unplayed):

| Question | Answer |

![Sample Validation Query Result](image/Q1.png)
![Sample Validation Query Result](image/Q2.png)
![Sample Validation Query Result](image/Q3.png)
![Sample Validation Query Result](image/Q4.png)
![Sample Validation Query Result](image/Q5.png)
![Sample Validation Query Result](image/Q6.png)
![Sample Validation Query Result](image/Q7.png)




### Standings Reconciliation

A dedicated reconciliation table (`gold_data.standings_reconciliation`)
compares WFI's own computed standings (`gold_data.team_performance`,
derived from match results) against football-data.org's official
Standings endpoint (`raw_data.wc_standings`, computed independently).

**Finding:** the two do not match for any team. Investigation traced
this to a real, structural cause rather than a bug: the official
Standings endpoint reflects group-stage-only results, while WFI's
computed table includes knockout-round wins for teams that advanced
(confirmed by tracing Argentina's individual match records — 3
group-stage matches plus 3 knockout matches, one of which is still
unplayed). This demonstrates the pipeline correctly distinguishes
between two genuinely different metrics — group standing vs.
tournament-wide performance — rather than treating a mismatch as
an unexplained error.


---