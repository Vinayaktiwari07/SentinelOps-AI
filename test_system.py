import httpx, os, sys, time, tempfile, subprocess, json, secrets


def test_system():
    with tempfile.TemporaryDirectory() as d:
        password = secrets.token_urlsafe()
        proc = subprocess.Popen(
            [sys.executable, "app.py"],
            env={
                **os.environ,
                "PORT": "18211",
                "SHOP_PORT": "19130",
                "DATA": d,
                "ADMIN_PASSWORD": password,
                "VIEWER_PASSWORD": password,
                "INTERVAL": ".28",
                "OLLAMA_URL": "http://127.0.0.1:1",
            },
        )

        def session(user):
            c = httpx.Client(
                base_url="http://127.0.0.1:18211/api/",
                headers={"x-ops": "1"},
                trust_env=False,
            )
            assert (
                c.post("login", json=dict(user=user, password=password)).status_code
                == 200
            )
            return c

        try:
            for _ in range(150):
                try:
                    c = session("Admin")
                    break
                except httpx.ConnectError:
                    time.sleep(0.25)
            viewer = session("Viewer")

            def wait(fn):
                for _ in range(120):
                    s = c.get("state").json()
                    if fn(s):
                        return s
                    time.sleep(0.2)
                raise AssertionError(str(s["records"])[:700])

            def action(**kw):
                return c.post("action", json=kw)

            wait(lambda s: len(s["history"]) >= 25)
            assert action(action="Shell").status_code == 422
            assert action(action="Delay", target="Host").status_code == 409
            for mode, target, result in [
                ("Outage", "Payment", "Approve"),
                ("Delay", "Product", "Deny"),
            ]:
                assert action(action=mode, target=target).is_success
                s = wait(
                    lambda s: s["records"]
                    and s["records"][0]["status"] == "Approval required"
                )
                r = s["records"][0]
                assert r["target"] == target
                args = dict(action=result, id=r["id"], hash=r["hash"])
                assert viewer.post("action", json=args).status_code == 403
                assert (
                    action(action="Approve", id=r["id"], hash="changed").status_code
                    == 409
                )
                assert action(**args).is_success
                assert action(**args).status_code == 409
                if result == "Approve":
                    final = wait(
                        lambda s: s["records"][0]["status"] == "Resolved"
                        and len(s["history"]) > 45
                    )
                    assert c.get("report/" + r["id"]).content.startswith(b"%PDF")
                    assert action(action="Publish", id=r["id"]).is_success
                    reply = c.post("ask", json={"text": "Payment outage"}).json()
                    assert "unavailable" in reply["provider"] and any(
                        x["source"] == r["id"] for x in reply["sources"]
                    )
                    if os.getenv("CAPTURE"):
                        json.dump(final, open("docs/replay.json", "w"))
                else:
                    assert c.get("state").json()["records"][0]["status"] == "Denied"
                    assert action(action="Stop", id=r["id"]).is_success
        finally:
            proc.terminate()
            proc.wait()
