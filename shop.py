"""Five isolated HTTP listeners. Only the controller owns fault state."""

import threading, time, json, os, secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import httpx

names = ["Gateway", "User", "Product", "Order", "Payment"]
edges = [[1, 2, 3], [], [], [4], []]
port = int(os.getenv("SHOP_PORT", "18740"))
fault = {}
client = httpx.Client(timeout=2, trust_env=False)


def request(i, trace):
    try:
        return client.get(
            f"http://127.0.0.1:{port+i}/checkout", headers={"X-Trace": trace}
        ).json()
    except Exception:
        return [
            dict(
                service=names[i], ms=None, status=0, message="Unreachable", trace=trace
            )
        ]


class Shop(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    disable_nagle_algorithm = True

    def log_message(self, *a):
        pass

    def do_GET(self):
        start = time.perf_counter()
        i = self.server.index
        trace = self.headers.get("X-Trace", "")[:24]
        children = []
        for j in edges[i]:
            children.extend(request(j, trace))
        time.sleep(0.002 + i * 0.0005)
        mode = (
            fault.get("mode")
            if fault.get("target") == names[i] and fault.get("until", 0) > time.time()
            else None
        )
        if mode == "Delay":
            time.sleep(0.18)
        status = (
            503
            if mode == "Outage"
            else 502 if any(x["status"] != 200 for x in children) else 200
        )
        msg = {
            503: "Local request rejected",
            502: "Dependency failed",
            200: ["Checkout", "Profile", "Catalog", "Order", "Payment authorized"][i],
        }[status]
        body = json.dumps(
            children
            + [
                dict(
                    service=names[i],
                    ms=round(1000 * (time.perf_counter() - start), 2),
                    status=status,
                    message=msg,
                    trace=trace,
                )
            ]
        ).encode()
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def boot():
    for i in range(5):
        s = ThreadingHTTPServer(("127.0.0.1", port + i), Shop)
        s.index = i
        threading.Thread(target=s.serve_forever, daemon=True).start()


def probe():
    return request(0, secrets.token_hex(6))
