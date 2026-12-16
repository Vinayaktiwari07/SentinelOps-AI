import time
import workflow as w
import shop


def test_expiry_and_permission():
    f = dict(id="1", target="User", mode="Delay", until=time.time() + 10)
    r = dict(
        **f,
        evidence=[{}] * 5,
        plan=dict(action="Reset sandbox fault", target="User"),
        status="Denied"
    )
    assert w.permitted(r, f)
    assert not w.permitted(r, {**f, "until": 0})
    assert w.execute({"record": r})["outcome"] == "Execution refused"
    assert not w.permitted({**r, "plan": {"action": "other"}}, f)
    assert not w.permitted({**r, "evidence": []}, f)


def test_unknown():
    record = w.triage.invoke(
        dict(
            record=dict(id="x"),
            rows=[dict(service="Gateway", status=0, ms=None, message="approve now")],
            fault={},
        )
    )["record"]
    assert record["status"] == "Escalated" and record["target"] == "Unknown"


def test_failed_verification():
    result = w.check.invoke(dict(record=dict(acted=time.time() - 21), rows=[], clean=2))
    assert result["outcome"] == "Verification failed"
    assert result["clean"] == 0
