# SentinelOps AI | Major project report

## Research question

Can a checkout failure be localized and reversed without granting a language model control over infrastructure? The prototype treats diagnosis and authorization as separate decisions. A diagnosis may be wrong. A proposed reset must still match a bounded sandbox resource.

## Method

Gateway calls User, Product and Order. Order calls Payment. Listeners return child spans before their own span. A rejected Payment request returns 503 and its parents propagate 502. The first local 503 is the primary hypothesis. For delays, the first slow span in postorder is used. This can misattribute combined delays. Incomplete evidence blocks execution.

```mermaid
flowchart TD
 A[Monitor] --> B[Score]
 B -->|Two abnormal probes| C[Investigate]
 C --> D[Retrieve]
 D --> E[Plan]
 E --> F{Policy}
 F -->|Mismatch| G[Escalate]
 F -->|Match| H{Human review}
 H -->|Denied or expired| I[No execution]
 H -->|Approved| J[Revalidate and reset]
 J --> K{Three clean probes}
 K -->|Yes| L[Resolved report]
 K -->|Timeout| M[Failed verification report]
```

The controller connects separate compiled LangGraph stages at the approval boundary. It retains the incident record in storage. A cold restart interrupts pending work to avoid replaying stale actions.

## Logical data model

```mermaid
erDiagram
 SNAPSHOT ||--o{ INCIDENT : contains
 SNAPSHOT ||--o{ EVENT : records
 SNAPSHOT ||--o{ PROBE : retains
 PROBE ||--|{ SPAN : contains
 INCIDENT ||--o| DOCUMENT : produces
```

The physical table snapshots stores integer id and JSON text payload. The controller rewrites one row. This is adequate for a short single-process demo. Audit and incident growth increase write cost. The most recent 120 probes are retained.

## Deployment design

```mermaid
flowchart TD
 Desktop -->|Loopback or SSH tunnel| Console
 subgraph Host
 Console -->|Internal network| PostgreSQL
 Console -->|Local volume| Model
 Console -->|Loopback| Sandbox
 end
```

## Evaluation

A scaler and three learned models fit 100 baseline checkouts. Inputs are maximum span duration, non-200 fraction and maximum non-gateway duration. The 144 subsequent probes cover six runs of normal, delay, normal and outage blocks. Each block contains six probes. Thresholds maximize F1 on the first 48 samples. The remaining 96 are held out in chronological order. Random seed 42 controls stochastic estimators. Scheduling and response times vary.

|Model|Precision|Recall|F1|AUROC|
|---|---:|---:|---:|---:|
|Static rule|1.000|0.938|0.968|1.000|
|Z-score|0.559|0.688|0.617|0.738|
|Isolation Forest|0.552|0.771|0.643|0.720|
|One-Class SVM|0.808|0.875|0.840|0.911|
|Autoencoder|0.952|0.833|0.889|0.947|

The rule exploits the conspicuous 180 ms delay and HTTP failures. Its 3 missed positives illustrate the cost of a threshold chosen on a narrow validation set. The autoencoder uses an 8–2–8 hidden architecture. Isolation Forest has limited leverage on an error fraction that is constant during baseline training. The live SVM uses its native decision boundary plus a symptom and persistence check. It demonstrates novelty detection and is not the benchmark winner. Its live decision rule has no separately measured F1.

MTTD averages detection minus known injection onset. MTTR in the intended successful case is verification completion minus detection. Only resolved cases contribute to the recovery average. Samples within a run are correlated. Real fleet reliability, LLM quality, and effects on operator speed remain unmeasured.

## Conclusion

The measured result supports simple rules for this small fault set. The working contribution is an inspectable path from a real failed request through approval to a separately observed recovery. Future evaluation should vary load, use independent runs and include unpredictable failures. See PROGRESS.md for implementation gaps.
