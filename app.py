import os, time, secrets, json, threading, io, hashlib, textwrap, logging
from contextlib import asynccontextmanager
from typing import Literal
import psutil, joblib, uvicorn
from fastapi import FastAPI, HTTPException, Request, WebSocket, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from reportlab.pdfgen.canvas import Canvas
import workflow as w, storage, shop, knowledge
from learning import root, train

lock = threading.RLock()
state = storage.read()
knowledge.books.update(state["documents"])
sessions = {}
attempts = []


def digest(p):
    return hashlib.scrypt(p.encode(), salt=salt, n=16384, r=8, p=1)


salt = secrets.token_bytes(16)
password = os.environ.get("ADMIN_PASSWORD") or secrets.token_urlsafe(15)
if not os.getenv("ADMIN_PASSWORD"):
    print("Local Admin password:", password, flush=True)
users = {
    k: digest(v)
    for k, v in [
        ("Admin", password),
        ("SRE", os.getenv("SRE_PASSWORD")),
        ("Viewer", os.getenv("VIEWER_PASSWORD")),
    ]
    if v
}
del password


def event(name, detail):
    state["audit"].insert(0, dict(time=time.time(), name=name, detail=detail))


def signature(r):
    return hashlib.sha256(json.dumps(r["plan"], sort_keys=True).encode()).hexdigest()


def tick(model):
    with lock:
        stamp = shop.fault.get("id")
    s = w.observe.invoke({"model": model})
    with lock:
        if stamp != shop.fault.get("id"):
            return
        now = time.time()
        h = state["history"]
        h.append(
            dict(
                time=now,
                rows=s["rows"],
                score=s["score"],
                forest=s["forest"],
                abnormal=s["abnormal"],
                cpu=psutil.cpu_percent(),
                memory=psutil.virtual_memory().percent,
            )
        )
        del h[:-120]
        records = state["records"]
        r = records[0] if records else {}
        if r.get("status") == "Verifying":
            result = w.check.invoke(
                dict(rows=s["rows"], clean=r.get("clean", 0), record=r)
            )
            r.update(clean=result["clean"], status=result["outcome"])
            event("Verification", f"{r['id']} • {r['clean']}/3 healthy")
            if r["status"] != "Verifying":
                r["end"] = now
                records[0] = w.write_report.invoke(result)["record"]
                event("Report", r["id"])
        elif r.get("status") == "Approval required" and now >= r["until"]:
            r["status"] = "Expired"
            event("Policy", "Approval expired " + r["id"])
        elif (
            len(h) > 1
            and all(i["abnormal"] for i in h[-2:])
            and r.get("id") != stamp
            and stamp
        ):
            base = dict(
                id=stamp,
                start=now,
                onset=shop.fault["onset"],
                until=shop.fault["until"],
                score=s["score"],
            )
            for step in w.triage.stream(
                dict(record=base, rows=s["rows"], fault=shop.fault.copy())
            ):
                name, update = next(iter(step.items()))
                record = update["record"]
                event(name, stamp + " • " + record.get("status", record["target"]))
            record["hash"] = signature(record)
            records.insert(0, record)
        elif (
            not stamp
            and len(h) > 1
            and all(i["abnormal"] for i in h[-2:])
            and r.get("status") not in ["Verifying", "Escalated"]
            and now - r.get("start", 0) > 30
        ):
            base = dict(id=secrets.token_hex(4), start=now, score=s["score"])
            records.insert(
                0,
                w.triage.invoke(dict(record=base, rows=s["rows"], fault={}))["record"],
            )
            event("Escalated", base["id"])
        if shop.fault and now >= shop.fault["until"]:
            shop.fault.clear()
            event("Safety", "Sandbox timeout")
        storage.save(state)


def worker(stop):
    shop.boot()
    path = root / "model.joblib"
    if not path.exists():
        train()
    model = joblib.load(path)
    while not stop.is_set():
        try:
            tick(model)
        except Exception:
            logging.exception("Sampling failed")
        stop.wait(float(os.getenv("INTERVAL", "1")))


@asynccontextmanager
async def lifespan(app):
    for r in state["records"]:
        if r["status"] in ["Approval required", "Verifying"]:
            r["status"] = "Interrupted"
            event("Restart", r["id"])
    stop = threading.Event()
    threading.Thread(target=worker, args=(stop,), daemon=True).start()
    yield
    stop.set()


app = FastAPI(lifespan=lifespan)


def role(token):
    name, expiry = sessions.get(token, (None, 0))
    if time.time() > expiry:
        raise HTTPException(401, "Login required")
    return name


@app.middleware("http")
async def security(req: Request, call_next):
    if req.url.path.startswith("/api/"):
        if req.method == "POST" and req.headers.get("x-ops") != "1":
            return Response(status_code=403)
        if req.url.path != "/api/login":
            try:
                req.state.role = role(req.cookies.get("ops"))
            except HTTPException:
                return Response(status_code=401)
    return await call_next(req)


class Login(BaseModel):
    user: str
    password: str = Field(max_length=256)


@app.post("/api/login")
def login(b: Login, res: Response):
    with lock:
        attempts[:] = [a for a in attempts if time.time() - a < 60]
        if len(attempts) >= 12:
            raise HTTPException(429, "Try again later")
        attempts.append(time.time())
        if not secrets.compare_digest(digest(b.password), users.get(b.user, b"")):
            raise HTTPException(401, "Invalid login")
        t = secrets.token_urlsafe(32)
        sessions[t] = (b.user, time.time() + 3600)
        res.set_cookie(
            "ops",
            t,
            httponly=True,
            samesite="strict",
            secure=os.getenv("HTTPS") == "1",
            max_age=3600,
        )
        event("Signed in", b.user)
        return b.user


@app.post("/api/logout")
def logout(req: Request, res: Response):
    sessions.pop(req.cookies.get("ops"), None)
    res.delete_cookie("ops")


def snapshot(user):
    with lock:
        return json.loads(
            json.dumps(
                {
                    **state,
                    "user": user,
                    "results": json.load(open("docs/results.json")),
                    "documents": list(knowledge.books),
                    "audit": state["audit"][:120],
                    "fault": shop.fault,
                }
            )
        )


@app.get("/api/state")
def current(req: Request):
    return snapshot(req.state.role)


@app.websocket("/stream")
async def stream(ws: WebSocket):
    import asyncio
    from urllib.parse import urlparse

    if urlparse(ws.headers.get("origin", "")).netloc != ws.headers.get("host"):
        return await ws.close()
    await ws.accept()
    try:
        while True:
            await ws.send_json(snapshot(role(ws.cookies.get("ops"))))
            await asyncio.sleep(1)
    except Exception:
        return


class Action(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["Delay", "Outage", "Approve", "Deny", "Publish", "Stop"]
    target: str = ""
    id: str = ""
    hash: str = ""


@app.post("/api/action")
def act(b: Action, req: Request):
    user = req.state.role
    if user == "Viewer":
        raise HTTPException(403, "Read only")
    with lock:
        now = time.time()
        if b.action in ["Delay", "Outage"]:
            if (
                b.target not in shop.names
                or shop.fault
                or any(r["status"] == "Verifying" for r in state["records"])
            ):
                raise HTTPException(409, "Invalid target or busy")
            shop.fault.update(
                target=b.target,
                mode=b.action,
                id=secrets.token_hex(4),
                onset=now,
                until=now + 180,
            )
            b.id = shop.fault["id"]
        elif b.action == "Stop":
            if shop.fault.get("id") != b.id:
                raise HTTPException(409)
            shop.fault.clear()
            for r in state["records"]:
                if r["id"] == b.id:
                    r["status"] = "Stopped"
        else:
            r = next((x for x in state["records"] if x["id"] == b.id), None)
            if not r:
                raise HTTPException(404)
            if b.action == "Publish":
                if r["status"] != "Resolved" or r.get("published"):
                    raise HTTPException(409)
                r["published"] = True
                knowledge.books[b.id] = state["documents"][b.id] = r["summary"]
            else:
                if (
                    r["status"] != "Approval required"
                    or signature(r) != b.hash
                    or b.hash != r["hash"]
                    or now >= r["until"]
                ):
                    raise HTTPException(409, "Invalid or expired plan")
                r.update(
                    reviewer=user,
                    acted=now,
                    status="Denied" if b.action == "Deny" else "Approved",
                )
                if b.action == "Approve":
                    event("Approved", user + " • " + b.id)
                    r["status"] = w.recovery.invoke({"record": r})["outcome"]
        event(b.action, user + " • " + b.id)
        storage.save(state)
        return True


class Query(BaseModel):
    text: str = Field(min_length=1, max_length=1500)


@app.post("/api/ask")
def ask(b: Query):
    r = next(iter(state["records"]), {})
    return knowledge.answer(
        b.text,
        " ".join(r.get(k, "") for k in ["id", "target", "mode", "reason", "status"]),
    )


@app.post("/api/document")
def upload(b: Query, req: Request):
    if req.state.role != "Admin":
        raise HTTPException(403)
    with lock:
        key = "DOC-" + secrets.token_hex(3)
        knowledge.books[key] = state["documents"][key] = knowledge.clean(b.text)
        event("Indexed", key)
        storage.save(state)
        return key


@app.get("/api/report/{key}")
def pdf(key: str):
    r = next((i for i in state["records"] if i["id"] == key), None)
    if not r:
        raise HTTPException(404)
    buf = io.BytesIO()
    c = Canvas(buf)
    c.setFillColorRGB(0.04, 0.1, 0.2)
    c.rect(0, 740, 600, 110, fill=1)
    c.setFillColorRGB(1, 1, 1)
    c.setFont("Helvetica-Bold", 21)
    c.drawString(35, 785, "SentinelOps AI   /   " + key)
    y = 710
    for title, value in [
        (
            "Incident",
            r["severity"] + "   " + r["status"] + "   " + r.get("summary", r["reason"]),
        ),
        ("Uncertainty", r["alternative"]),
        (
            "Detection",
            "One-Class SVM decision anomaly "
            + str(r["score"])
            + " at "
            + time.ctime(r["start"]),
        ),
        ("Recovery", str(r["plan"])),
        ("Reviewer", r.get("reviewer", "Pending")),
        ("Trace", r["evidence"][0]["trace"]),
        (
            "Before and after",
            " | ".join(
                f"{x['service']} {x['status']} {x['ms']} ms"
                for x in r["evidence"] + r.get("after", [])
            ),
        ),
        (
            "Duration",
            str(round(r["end"] - r["start"], 2)) + " s" if "end" in r else "Open",
        ),
        (
            "Timeline",
            " / ".join(
                time.strftime("%H:%M:%S", time.gmtime(i["time"])) + " " + i["name"]
                for i in reversed(state["audit"])
                if key in i["detail"]
            ),
        ),
    ]:
        c.setFillColorRGB(0.05, 0.35, 0.58)
        c.setFont("Helvetica-Bold", 11)
        c.drawString(35, y, title)
        y -= 16
        c.setFillColorRGB(0.09, 0.14, 0.2)
        c.setFont("Helvetica", 10)
        for line in textwrap.wrap(value, 95):
            c.drawString(35, y, line)
            y -= 13
        y -= 10
    c.save()
    return Response(buf.getvalue(), media_type="application/pdf")


app.mount("/", StaticFiles(directory="frontend/dist", html=True))
if __name__ == "__main__":
    uvicorn.run(
        app, host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "8000"))
    )
