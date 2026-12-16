# Release status

Implemented and exercised on Linux with Python 3.12 and SQLite

- Five loopback HTTP listeners, checkout traffic, correlated spans, host CPU and RAM samples, delay and outage scenarios.
- Scaled SVM detector, Isolation Forest scoring, five-way benchmark and React dashboard.
- LangGraph deterministic stages, evidence ranking by trace order, retrieval, approval hash check, restricted reset, verification, reports, report indexing and audit.
- Four pytest cases plus a Chromium login-to-resolution test. TypeScript check and Vite build passed. A pytest dependency emitted a deprecation warning.
- Hosted version is a read-only captured run. It has no cloud monitor or live recovery.

Implemented but unverified on target platforms

- Windows launch and GitHub scripts, Compose and PostgreSQL snapshot backend, CI, successful Ollama generation. Unreachable-provider fallback tested.

Partial work and next milestones

1. Replace the single snapshot with normalized tables and migrations, transactional approval consumption, durable queues and restart reconciliation. Pending actions currently become Interrupted. Add per-user identity, refresh rotation, rate limits beyond login, audit retention and external secret management before wider access.
2. Split listeners into independent services, add PostgreSQL business queries and Redis, standard OpenTelemetry propagation, Prometheus, Grafana and trace/log storage. Current traces are custom, with no container telemetry, comprehensive log parsing or external integrations.
3. Extend one-probe features and two-sample persistence with rolling windows, drift monitoring, public dataset adapters, MLflow registry and validation-based promotion. Add repeated independent evaluation, uncertainty intervals and ROC/PR plots.
4. Add PDF ingestion, semantic embeddings, Qdrant, reranking and evaluated LLM investigation. Current notes are pasted text, hybrid lexical retrieval and optional Ollama answers. Graph stages are deterministic and do not implement autonomous LLM planning, retries or durable LangGraph checkpoints.
5. Add rollback adapters, more scenarios, multi-incident correlation, analytics exports, mobile QA, cloud CI delivery and Kubernetes. No paid resources created. No independent agent, retrieval, drift or production performance measurements.
