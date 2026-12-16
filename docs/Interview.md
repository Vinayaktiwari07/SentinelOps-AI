# Placement guide

**Resume** • Built a FastAPI and React incident-response lab with five HTTP services, One-Class SVM detection, LangGraph investigation, approval-bound recovery and PDF postmortems. Compared five detectors on a chronological 96-probe holdout.

## 30-second pitch

I built SentinelOps to investigate a checkout outage from the first failing dependency to verified recovery. It trains on local traffic, captures a shared trace across five services and proposes a restricted fix. A human approves the exact plan. I tested denial, stale approvals and recovery failures. A simple rule won my controlled benchmark, which shaped how I explain when ML adds value.

## Two-minute explanation

Start with a failing checkout. The gateway shows 502, but the payment service returns 503. Following one trace gives me a stronger hypothesis than looking only at the gateway. My five listeners make real calls while the simulator controls one service at a time.

I fit a scaler on normal requests, then use One-Class SVM to flag novelty. A symptom check and two consecutive anomalous probes limit noisy alerts. I compared this approach with a static score, Z-score, Isolation Forest and a bottleneck network. On this small controlled dataset, the static score had the best F1. Fixed delays are unusually easy to distinguish. I would test unseen faults and more realistic traffic before promoting any model.

The workflow runs typed graph stages for evidence, retrieval, planning and policy. It ranks runbooks with BM25 and character similarity. Ollama can summarize retrieved context, but the system remains usable when it is unavailable. An operator reviews the plan, and the server checks the role, plan digest, target, incident and expiry. Only the registered fault can be cleared.

Finally, I require three healthy checkouts, generate a report and let an operator decide whether to reuse it. My next engineering priority is durable transactional state for multiple workers.

## Five-minute demo

- 0–1 minute — Show the gateway trace and open the latency chart. Explain how the local model was fitted.
- 1–2 — Trigger Payment 503. Show the incident and distinguish local and propagated errors.
- 2–3 — Read the matched runbook and compare the target to the fault. Approve, then watch verification.
- 3–4 — Open the PDF, approve it for retrieval and ask Copilot about Payment.
- 4–5 — Deny a Product delay, stop the simulation, and compare benchmark F1 and project limitations.

## Technical questions

1. **Why novelty detection?** Many possible faults lack labeled examples.
2. **Why train on normal traffic?** The learner estimates ordinary behavior before seeing injected failures.
3. **Why scale?** Milliseconds and fractions have very different units.
4. **What does the SVM learn?** A kernel boundary around ordinary observations.
5. **What is nu?** A bound related to training errors and support-vector fraction.
6. **Why negate the decision function?** Positive displayed values then indicate outliers.
7. **What is an isolation tree?** Recursive random splits isolate unusual samples in few steps.
8. **Why did the forest struggle?** Constant baseline error rates provide no useful split on that feature.
9. **How does the autoencoder learn?** It reconstructs standardized inputs through a two-unit bottleneck.
10. **How is reconstruction scored?** Mean squared error across features.
11. **Why chronological splitting?** Future observations cannot influence baseline fitting.
12. **Why validation?** Pick thresholds before scoring the holdout.
13. **What is precision?** True positives divided by predicted positives.
14. **What is recall?** Detected positives divided by actual positives.
15. **Why F1?** It balances precision and recall through their harmonic mean.
16. **What does AUROC measure?** Ranking across positive and negative examples.
17. **What is AP?** Precision weighted by improvements in recall.
18. **Which model won?** The static rule on these low-noise scenarios.
19. **Why retain the SVM?** To demonstrate learned novelty and compare behavior with operational checks.
20. **Are benchmark scores live guarantees?** No. Thresholds and persistence differ.
21. **What is the temporal window?** Two consecutive anomalous checkouts for opening an incident.
22. **How do you detect drift?** A future monitor could compare recent feature distributions with baseline quantiles.
23. **What is a span?** A service operation with timing, outcome and trace ID.
24. **Why propagate an ID?** It ties a parent failure to its child requests.
25. **How is the cause ranked?** Local 503 first, then first slow span in child-first order.
26. **Can this prove causation?** No. Scheduling or simultaneous delays can mislead the heuristic.
27. **What happens with missing spans?** Policy refuses a reset when fewer than five are available.
28. **Why LangGraph?** It gives typed state transitions and observable stage outputs.
29. **How do agents communicate?** Each stage returns updated fields to shared state.
30. **Is this fully autonomous?** Investigation is deterministic and execution requires approval.
31. **How does Copilot differ from the executor?** Copilot returns text. Only the executor changes the fault.
32. **What is retrieval augmentation?** Supply retrieved evidence to an answer generator.
33. **What does BM25 add?** Term relevance weighted by document frequency and length.
34. **Why character features?** They match overlapping fragments and some spelling variations.
35. **Are these semantic embeddings?** No. The index is lexical.
36. **How do you limit hallucination?** Return inspectable sources and keep generation advisory.
37. **What happens without Ollama?** Present incident context with ranked excerpts.
38. **How is prompt injection contained?** Text has no tool permissions or route into recovery parameters.
39. **Why hash the plan?** Compare the reviewed version to the current stored plan.
40. **What prevents duplicate reset?** Serialized status checks and removal of the active fault.
41. **How is denial handled?** The incident becomes Denied and the simulation remains until stopped or expired.
42. **Why three clean requests?** One good response may be transient.
43. **How is a failed verification handled?** After the observation timeout it records a failed outcome.
44. **What survives restart?** Stored records and local artifacts survive. Pending approvals are interrupted.
45. **Why restrict the Docker socket?** The reset needs no host-level control.
46. **How would Prometheus integrate?** Expose counters and histograms for an internal scraper in a later release.
47. **Why WebSockets?** The server pushes updated state over an open connection.
48. **What limits scale?** A process lock and a single rewritten snapshot.
49. **How would you support hundreds of services?** Partition telemetry, queue investigations and atomically consume approvals.
50. **Docker versus Kubernetes?** Docker runs containers. Kubernetes reconciles distributed workloads and service placement.
