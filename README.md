# SentinelOps AI

**Observe. Reason. Recover.** A local SRE lab for tracing a failed checkout to its dependency, reviewing a bounded recovery and verifying the result against new traffic.

![Live console](docs/dashboard.png)

## Run on Windows 11

Extract the ZIP into Downloads. With Python 3.12 x64 installed, double-click **Install-on-D.cmd**. It refuses to overwrite an existing D:\SentinelOps-AI. If already extracted there, run **Start.cmd** directly. Internet is needed for the first package installation. No Node installation is required to run the bundled UI.

Use Admin and the random password printed in the terminal. Keep that window open. Wait for calibration on 100 checkouts. Open http://127.0.0.1:8000 if the browser did not start. Stop with Ctrl+C. The password changes next launch unless set in the environment.

## Linux and development

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

The service binds to localhost. Avoid multiple workers. Reserve ports 18740–18744 for the five loopback HTTP services. Set SHOP_PORT to change the base or PORT for the console. Rebuild with Node 22.12+ using `cd frontend && npm ci && npm test && npm run build`. The npm test command checks TypeScript. Commit rebuilt dist with changes.

## Demonstration

1. Inspect Overview and Service traces. Each checkout has one shared trace ID.
2. Under Simulation lab choose Payment and Return 503. Wait for two anomalous samples.
3. In Incidents contrast Payment's 503 with Order and Gateway 502s. Inspect the source citations, action and verification condition.
4. Approve reset. Three clean probes complete verification. Open PDF, review it, then add it to Knowledge.
5. Ask Copilot about Payment failures. Try Product with Add 180 ms and deny the next plan. Denial leaves the fault active. Stop it in Simulation lab or wait for its 180-second expiry.

![Incident evidence](docs/incident.png)

## Design

```mermaid
flowchart TD
  UI[React and Recharts] <-->|HTTP and WebSocket| API[FastAPI]
  API --> G[LangGraph stages]
  G --> M[One-Class SVM and Isolation Forest]
  G --> K[BM25 and character TF-IDF]
  K --> O[Optional Ollama]
  API --> D[(SQLite or PostgreSQL)]
  G --> P[Restricted reset]
  P --> S[Sandbox fault state]
  S --> H[Checkout listeners]
  H --> G
```

See [engineering report](docs/Report.md), [implementation status](PROGRESS.md) and [placement guide](docs/Interview.md).

## Configuration and security

Set ADMIN_PASSWORD, SRE_PASSWORD and VIEWER_PASSWORD as environment variables to enable fixed role accounts. The local script does not source .env. Compose reads .env. Set DATA for storage, DATABASE_URL for PostgreSQL and INTERVAL for seconds between probes (default 1). Set HTTPS=1 only behind TLS. Optional OLLAMA_URL should point at a trusted Ollama server with MODEL installed. Without it, Copilot returns incident context and ranked snippets.

Role passwords are hashed in memory using scrypt. Random HttpOnly strict cookies expire after an hour. State-changing requests require X-Ops header value 1. Viewers have no action access. Only Admin can index notes. Retrieved text has no execution path. Approval binds to incident, plan hash and expiry. The only recovery clears an active matching in-memory sandbox fault. Never load an untrusted model.joblib. Use isolated data directories. The local app prints its generated password to the console, so always set a secret for hosted use.

## API and tests

Open /docs for schemas. POST /api/login with user and password, retain the cookie, GET /api/state and connect /stream with same origin. POST /api/action with action and target for Delay or Outage, id and hash for Approve or Deny. POST /api/ask or /api/document with text. GET /api/report/{key} returns PDF. Use the custom header on every POST.

Run `python -m pytest -q` with DATABASE_URL unset. Optional browser test requires Playwright and Chromium. Set CHROME to the browser executable and run `python browser_check.py`. For the benchmark stop the app, set DATA to a new directory and run `python learning.py`. This rewrites docs/results.json and docs/experiment.csv. Keep the data directory for the matching baseline and model. A fresh DATA path on startup trains a new model.

## Results

In one controlled benchmark, F1 was 0.968 for the static rule, 0.889 for the autoencoder, 0.840 for One-Class SVM, 0.643 for Isolation Forest and 0.617 for Z-score. These scores reflect synthetic failure scenarios executed over real HTTP. Read the report before citing them.

## GitHub and deployment

On a fresh extracted copy, with Git and GitHub CLI installed, Publish-GitHub.cmd creates a **private** repository under the signed-in account. It stops on an existing local repo. Review files before publishing modified copies. The workflow runs checks and builds the container. It does not release to a cloud account.

For Docker Desktop or a private Linux VM, copy .env.example to .env and set long random URL-safe ADMIN_PASSWORD and POSTGRES_PASSWORD values. Run `docker compose up -d --build`, inspect with `docker compose logs console`, stop with `docker compose down`. Retain named volumes. For a separate reset use a fresh Compose project name. Never share .env.

On an OCI Ubuntu VM with Docker Compose installed, restrict SSH to your IP and forward port 8000 via SSH. Keep the database and listener ports private. Use a TLS proxy with WebSocket forwarding and HTTPS=1 before considering broader access. Back up the database with pg_dump and copy the model volume while stopped. Restore into a separate database with psql and a new matching model volume, then test a full incident. Container and cloud instructions are unverified.
