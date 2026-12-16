/// <reference types="vite/client" />
import React, { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  ShieldCheck,
  LayoutDashboard,
  Activity,
  FlaskConical,
  Network,
  BookOpen,
  Bot,
  History,
  TriangleAlert,
  LogOut,
  Clock3,
  Boxes,
  Radio,
  Menu,
  ChartSpline,
  CheckCircle2,
} from "lucide-react";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
} from "recharts";
import "./style.css";
const pages = [
  "Overview",
  "Incidents",
  "Service traces",
  "Simulation lab",
  "Model results",
  "Knowledge",
  "Copilot",
  "Audit trail",
];
const icons = [
  LayoutDashboard,
  TriangleAlert,
  Network,
  FlaskConical,
  ChartSpline,
  BookOpen,
  Bot,
  History,
];
const stamp = (v: number) => new Date(v * 1000).toLocaleTimeString("en-GB");
const replay = !!(window as any).capture;
const brand = (
  <div className="brand">
    <ShieldCheck size={31} />
    SentinelOps <em>AI</em>
  </div>
);
function App() {
  const [s, set] = useState<any>((window as any).capture),
    [page, go] = useState(0),
    [error, warn] = useState(""),
    [target, pick] = useState("Payment"),
    [query, type] = useState(""),
    [reply, show] = useState<any>(),
    [collapsed, toggle] = useState(false),
    [metric, choose] = useState("Latency"),
    [idx, focus] = useState(0);
  async function api(path: string, data?: any) {
    const res = await fetch("/api/" + path, {
      method: data ? "POST" : "GET",
      headers: { "Content-Type": "application/json", "X-Ops": "1" },
      body: JSON.stringify(data),
    });
    if (!res.ok) {
      if (res.status === 401) set(null);
      throw Error(
        (await res.json().catch(() => null))?.detail || "Session ended",
      );
    }
    return res.json();
  }
  async function run(fn: any) {
    warn("");
    try {
      await fn();
    } catch (e: any) {
      warn(e.message);
    }
  }
  useEffect(() => {
    if (replay) return;
    let ws: WebSocket,
      t: any,
      done = false;
    async function connect() {
      try {
        set(await api("state"));
        if (done) return;
        ws = new WebSocket(location.origin.replace(/^http/, "ws") + "/stream");
        ws.onmessage = (e) => set(JSON.parse(e.data));
        ws.onclose = () => {
          if (!done) t = setTimeout(connect, 1800);
        };
      } catch {
        if (!done) set(null);
      }
    }
    connect();
    return () => {
      done = true;
      clearTimeout(t);
      ws?.close();
    };
  }, [!!s]);
  if (!s)
    return (
      <section className="login">
        {brand}
        <h1>Operations console</h1>
        <p>Observe. Reason. Recover.</p>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            const body = Object.fromEntries(new FormData(e.currentTarget));
            run(async () => {
              await api("login", body);
              set(await api("state"));
            });
          }}
        >
          <select name="user">
            <option>Admin</option>
            <option>SRE</option>
            <option>Viewer</option>
          </select>
          <input
            name="password"
            type="password"
            placeholder="Password"
            required
          />
          <button>Sign in</button>
        </form>
        {error}
      </section>
    );
  const h = s.history,
    last = h.at(-1),
    rows = last?.rows || [],
    records = s.records,
    r = records[idx] || records[0],
    can = !replay && s.user != "Viewer";
  const series = h.map((x: any) => ({
    time: stamp(x.time),
    Latency: x.rows.at(-1).ms,
    Anomaly: x.score,
    CPU: x.cpu,
  }));
  const slow = (x: any) => x.status != 200 || x.ms > 130;
  const good = rows.filter((x: any) => !slow(x)).length,
    online = replay || (last && Date.now() / 1000 - last.time < 6);
  const avg = (key: string) => {
    let a = records.filter((x: any) => x[key] && (key !== "end" || x.status === "Resolved"));
    return a.length
      ? (
          a.reduce(
            (sum: number, x: any) => sum + Math.abs(x[key] - x.start),
            0,
          ) / a.length
        ).toFixed(1) + " s"
      : "—";
  };
  const action = (action: string, obj: any = {}) =>
    run(async () => {
      await api("action", { action, target, id: obj.id, hash: obj.hash });
      set(await api("state"));
      focus(0);
      go(1);
    });
  const table = (list: any[]) => (
    <div className="table">
      {list.map((x) => (
        <div className="row" key={x.service}>
          <b>
            <Boxes size={16} />
            {x.service}
          </b>
          <span className={slow(x) ? "bad" : "ok"}>
            {slow(x) ? "Degraded" : "Healthy"}
          </span>
          <span>{x.ms ?? "—"} ms</span>
          <span>HTTP {x.status || "—"}</span>
        </div>
      ))}
    </div>
  );
  const events = (
    <section>
      <h3>Workflow activity</h3>
      {s.audit.slice(0, page === 0 ? 5 : 120).map((a: any, i: number) => (
        <div key={i} className="event">
          <Radio size={16} />
          <div>
            <b>{a.name}</b>
            <small>{a.detail}</small>
          </div>
          <time>{stamp(a.time)}</time>
        </div>
      ))}
    </section>
  );
  return (
    <div className={collapsed ? "shell mini" : "shell"}>
      <aside>
        {brand}
        {pages.map((p, i) => {
          let Icon = icons[i];
          return (
            <button
              key={p}
              title={p}
              className={page === i ? "active" : ""}
              onClick={() => {
                go(i);
                warn("");
              }}
            >
              <Icon size={18} />
              <span>{p}</span>
            </button>
          );
        })}
        <footer>
          {replay ? "Recorded session" : s.user}
          {!replay && (
            <button
              onClick={() =>
                run(async () => {
                  await api("logout", {});
                  location.reload();
                })
              }
            >
              <LogOut size={16} />
              Sign out
            </button>
          )}
        </footer>
      </aside>
      <main>
        <header>
          <button
            aria-label="Toggle sidebar"
            onClick={() => toggle(!collapsed)}
          >
            <Menu size={19} />
          </button>{" "}
          Workspace / <b>Checkout sandbox</b>
          <em className={online ? "ok" : "bad"}>
            {replay
              ? "Recorded run • read only"
              : online
                ? "Live telemetry"
                : "Waiting for telemetry"}
          </em>
        </header>
        <article>
          <div className="title">
            <div>
              <h1>{page === 0 ? "System overview" : pages[page]}</h1>
              <p>
                {replay
                  ? "Captured HTTP traffic • " +
                    new Date(last.time * 1000).toLocaleDateString()
                  : "Observe. Reason. Recover."}
              </p>
            </div>
            {page === 0 && (
              <button onClick={() => go(replay ? 1 : 3)}>
                {replay ? "Inspect incident" : "Run simulation"}
              </button>
            )}
          </div>
          {error && <p className="bad">{error}</p>}
          {page === 0 && (
            <>
              <div className="cards">
                {[
                  ["Healthy services", last ? good + " / 5" : "—", Boxes],
                  [
                    "Gateway latency",
                    last ? rows.at(-1).ms + " ms" : "—",
                    Activity,
                  ],
                  ["Incidents", records.length, TriangleAlert],
                  ["Mean recovery", avg("end"), Clock3],
                ].map(([label, value, I]: any) => (
                  <section key={label}>
                    <small>
                      {label}
                      <I size={18} />
                    </small>
                    <strong>{value}</strong>
                  </section>
                ))}
              </div>
              <div className="grid">
                <section>
                  <h3>
                    Checkout telemetry
                    <select
                      aria-label="Metric"
                      value={metric}
                      onChange={(e) => choose(e.target.value)}
                    >
                      {["Latency", "Anomaly", "CPU"].map((x) => (
                        <option key={x}>{x}</option>
                      ))}
                    </select>
                  </h3>
                  <small>
                    {metric === "Latency"
                      ? "Gateway duration (ms)"
                      : metric === "CPU"
                        ? "Host CPU (%)"
                        : "One-Class SVM • negative decision function"}
                  </small>
                  <ResponsiveContainer width="100%" height={220}>
                    <AreaChart
                      data={series}
                      margin={{ top: 20, right: 12, bottom: 0, left: -12 }}
                    >
                      <defs>
                        <linearGradient id="fill" x1="0" y1="0" x2="0" y2="1">
                          <stop
                            offset="0%"
                            stopColor="#39caff"
                            stopOpacity=".38"
                          />
                          <stop
                            offset="100%"
                            stopColor="#39caff"
                            stopOpacity="0"
                          />
                        </linearGradient>
                      </defs>
                      <CartesianGrid
                        vertical={false}
                        stroke="#26354b"
                        strokeDasharray="3 5"
                      />
                      <XAxis dataKey="time" minTickGap={36} />
                      <YAxis width={55} />
                      <Tooltip
                        contentStyle={{ background: "#142238", border: "none" }}
                      />
                      <Area
                        type="linear"
                        dataKey={metric}
                        stroke="#41ccfa"
                        strokeWidth={2}
                        fill="url(#fill)"
                        isAnimationActive={false}
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </section>
                {events}
              </div>
              <section>
                <h3>
                  Service health <small>{last && stamp(last.time)}</small>
                </h3>
                {table(rows)}
              </section>
            </>
          )}
          {page === 1 && (
            <>
              <section>
                <h3>
                  Incident history <small>Mean detection {avg("onset")}</small>
                </h3>
                {!r && <p>Waiting for two consecutive anomalous traces.</p>}
                {records.map((x: any, i: number) => (
                  <button
                    className="incident"
                    key={x.id}
                    onClick={() => focus(i)}
                  >
                    {x.severity} · {x.id}　{x.target} / {x.mode}
                    <em>{x.status}</em>
                  </button>
                ))}
              </section>
              {r && (
                <section>
                  <h3>
                    {r.target} investigation{" "}
                    <span className={r.status === "Resolved" ? "ok" : "bad"}>
                      {r.status}
                    </span>
                  </h3>
                  <p>
                    {r.reason}. {r.alternative}
                  </p>
                  {table(r.evidence)}
                  <p>
                    Trace {r.evidence[0].trace} • SVM score {r.score}
                  </p>
                  {r.sources.map((x: any) => (
                    <p key={x.source}>
                      {x.source} · {x.text}
                    </p>
                  ))}
                  <h3>{r.plan.action}</h3>
                  <p>{Object.values(r.plan).slice(1).join(" · ")}</p>
                  {can && r.status === "Approval required" && (
                    <>
                      <button onClick={() => action("Approve", r)}>
                        Approve reset
                      </button>{" "}
                      <button
                        className="secondary"
                        onClick={() => action("Deny", r)}
                      >
                        Deny
                      </button>
                    </>
                  )}
                  {r.summary && <p>{r.summary}</p>}
                  {!replay && (
                    <a href={"/api/report/" + r.id} target="_blank">
                      Open PDF
                    </a>
                  )}
                  {can && r.status === "Resolved" && !r.published && (
                    <button onClick={() => action("Publish", r)}>
                      Add report to knowledge
                    </button>
                  )}
                </section>
              )}
            </>
          )}
          {page === 2 && (
            <section>
              <h3>Gateway → User · Product · Order → Payment</h3>
              {h
                .slice()
                .reverse()
                .map((x: any) => (
                  <details key={x.time}>
                    <summary>
                      {stamp(x.time)}　{x.rows[0].trace}　
                      {x.abnormal ? "Anomaly" : "Normal"}
                    </summary>
                    {table(x.rows)}
                    <p>{x.rows.map((i: any) => i.message).join(" / ")}</p>
                  </details>
                ))}
            </section>
          )}
          {page === 3 && (
            <section>
              <h3>Controlled faults</h3>
              <p>
                One service at a time. Faults automatically stop after 180
                seconds.
              </p>
              {!can ? (
                <p>Read only</p>
              ) : s.fault.id ? (
                <button onClick={() => action("Stop", s.fault)}>
                  Stop {s.fault.target} simulation
                </button>
              ) : (
                <>
                  <select value={target} onChange={(e) => pick(e.target.value)}>
                    {["Payment", "Order", "Product", "User", "Gateway"].map(
                      (x) => (
                        <option key={x}>{x}</option>
                      ),
                    )}
                  </select>{" "}
                  <button onClick={() => action("Outage")}>Return 503</button>{" "}
                  <button onClick={() => action("Delay")}>Add 180 ms</button>
                </>
              )}
            </section>
          )}
          {page === 4 && (
            <section>
              <h3>Controlled benchmark</h3>
              <p>
                96 held-out probes • 4 scenario runs. Live scoring uses
                One-Class SVM with a symptom check.
              </p>
              {Object.entries(s.results).map(([k, x]: any) => (
                <div key={k}>
                  <h3>
                    {k}
                    <small>F1 {x.F1.toFixed(3)}</small>
                  </h3>
                  <progress max={1} value={x.F1} />
                  <p>
                    Precision {x.precision.toFixed(3)} · Recall{" "}
                    {x.recall.toFixed(3)} · AUROC {x.AUROC.toFixed(3)}
                  </p>
                </div>
              ))}
            </section>
          )}
          {page === 5 && (
            <section>
              <h3>Indexed sources</h3>
              {s.documents.map((x: string) => (
                <p key={x}>{x}</p>
              ))}
              {can && s.user === "Admin" && (
                <>
                  <textarea
                    placeholder="Paste a runbook (up to 1,500 characters)"
                    maxLength={1500}
                    value={query}
                    onChange={(e) => type(e.target.value)}
                  />
                  <button
                    onClick={() =>
                      run(async () => {
                        await api("document", { text: query });
                        type("");
                      })
                    }
                  >
                    Index runbook
                  </button>
                </>
              )}
            </section>
          )}
          {page === 6 && (
            <section>
              <h3>Incident assistant</h3>
              {replay ? (
                <p>Start the local server for interactive retrieval.</p>
              ) : (
                <>
                  <textarea
                    placeholder="Ask about a service or the latest incident"
                    value={query}
                    onChange={(e) => type(e.target.value)}
                  />
                  <button
                    onClick={() =>
                      run(async () => show(await api("ask", { text: query })))
                    }
                  >
                    Ask Copilot
                  </button>
                  {reply && (
                    <>
                      <p>
                        {reply.provider} · {reply.answer}
                      </p>
                      {reply.sources.map((x: any) => (
                        <p key={x.source}>
                          {x.source} · {x.text}
                        </p>
                      ))}
                    </>
                  )}
                </>
              )}
            </section>
          )}
          {page === 7 && events}
        </article>
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
