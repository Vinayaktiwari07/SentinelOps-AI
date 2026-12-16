from typing import TypedDict
from langgraph.graph import StateGraph, START, END
import time, shop, knowledge, learning


class State(TypedDict, total=False):
    rows: list
    model: tuple
    score: float
    forest: float
    abnormal: bool
    record: dict
    fault: dict
    clean: int
    outcome: str


def chain(*steps):
    g = StateGraph(State)
    last = START
    for fn in steps:
        g.add_node(fn.__name__, fn)
        g.add_edge(last, fn.__name__)
        last = fn.__name__
    g.add_edge(last, END)
    return g.compile()


def monitor(s):
    return {"rows": shop.probe()}


def detect(s):
    scale, forest, svm = s["model"]
    x = learning.features(s["rows"])
    score = float(-svm.decision_function(scale.transform(x))[0])
    return dict(
        score=round(score, 4),
        forest=learning.live((scale, forest), x),
        abnormal=score > 0 and (x[0][1] > 0 or x[0][0] > 130),
    )


observe = chain(monitor, detect)


def investigate(s):
    rows = s["rows"]
    r = s["record"]
    local = [i for i in rows if i["status"] == 503]
    slow = [i for i in rows if (i["ms"] or 0) > 130]
    candidates = local or slow
    target = candidates[0]["service"] if candidates else "Unknown"
    mode = "Outage" if local else "Delay"
    reason = (
        "Local 503 precedes parent failure"
        if local
        else "First slow span in postorder" if slow else "Incomplete trace"
    )
    return dict(
        record={
            **r,
            "target": target,
            "mode": mode,
            "evidence": rows,
            "reason": reason,
            "alternative": "Dependency saturation or scheduling delay. Host diagnostics unavailable.",
            "severity": "P1" if local else "P2",
        }
    )


def research(s):
    r = s["record"]
    return dict(
        record={**r, "sources": knowledge.search(r["mode"] + " " + r["reason"])}
    )


def plan(s):
    r = s["record"]
    return dict(
        record={
            **r,
            "plan": dict(
                action="Reset sandbox fault",
                target=r["target"],
                risk="Low • sandbox only",
                permission="SRE or Admin",
                verification="Three consecutive successful checkouts under 130 ms",
                rollback="Stop simulation and escalate on failure. No automatic reinjection.",
            ),
        }
    )


def permitted(r, f):
    return bool(
        f
        and r["target"] in shop.names
        and r["target"] == f.get("target")
        and r["mode"] == f["mode"]
        and r["id"] == f["id"]
        and time.time() < f["until"]
        and r["plan"]["action"] == "Reset sandbox fault"
        and r["plan"]["target"] == r["target"]
        and len(r["evidence"]) == 5
    )


def policy(s):
    r = s["record"]
    return dict(
        record={
            **r,
            "status": "Approval required" if permitted(r, s["fault"]) else "Escalated",
        }
    )


triage = chain(investigate, research, plan, policy)


def execute(s):
    r = s["record"]
    if r["status"] != "Approved" or not permitted(r, shop.fault):
        return dict(outcome="Execution refused")
    shop.fault.clear()
    return dict(outcome="Verifying")


recovery = chain(execute)


def verify(s):
    healthy = len(s["rows"]) == 5 and all(
        x["status"] == 200 and x["ms"] < 130 for x in s["rows"]
    )
    n = s["clean"] + 1 if healthy else 0
    return dict(
        clean=n,
        outcome=(
            "Resolved"
            if n >= 3
            else (
                "Verification failed"
                if time.time() - s["record"]["acted"] > 20
                else "Verifying"
            )
        ),
    )


def report(s):
    r = s["record"]
    return dict(
        record={
            **r,
            "after": s["rows"],
            "summary": f"{r['target']} {r['mode']} • {s['outcome']}. {r['reason']}. Compare dependency latency and alert on repeated failures.",
        }
    )


check = chain(verify)
write_report = chain(report)
