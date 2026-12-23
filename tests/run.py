"""Imports every flow into a running Node-RED, presses its button and reads what comes out at the debug nodes."""
import http.server, json, os, pathlib, sys, threading, time, urllib.parse, urllib.request
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import cases

RED, PORT = os.environ.get("NODE_RED", "http://127.0.0.1:1880"), 9000
HERE = f"http://127.0.0.1:{PORT}"
results, asked = [], []


class StandIn(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])) or "null")
        if self.path == "/collect":
            results.append(body)
            return self.reply(200, {})
        self.answer(body)

    def do_GET(self):
        self.answer(None)

    def answer(self, body):
        asked.append({"path": urllib.parse.unquote(self.path), "body": body, "key": self.headers["Authorization"]})
        self.reply(*cases.answer(asked[-1], asked))

    def reply(self, status, body):
        text = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(text)))
        self.end_headers()
        self.wfile.write(text)

    def log_message(self, *_):
        pass


def call(path, body=None, method="POST"):
    request = urllib.request.Request(RED + path, json.dumps(body).encode() if body is not None else None, method=method,
                                     headers={"Content-Type": "application/json", "Node-RED-Deployment-Type": "full"})
    return urllib.request.urlopen(request, timeout=20).read()


def ready():
    for _ in range(90):
        try:
            return call("/flows", method="GET")
        except OSError:
            time.sleep(1)
    raise SystemExit("Node-RED did not start")


def run(name, settings, start, expected, live=False):
    """Deploys flows/<name>.json with these settings; the outputs that matter are also posted back to this script."""
    text = pathlib.Path("flows", name + ".json").read_text(encoding="utf-8")
    if not live:
        for real, ours in cases.REPLACE.items():
            assert real in text or name not in cases.USES.get(real, []), (name, real)
            text = text.replace(real, ours.format(here=HERE, port=PORT))
    nodes = json.loads(text)
    tab = nodes[0]
    secrets = {}
    for item in tab["env"]:
        if item["name"] in settings:
            if item["type"] == "cred":
                secrets[item["name"]] = settings[item["name"]]
            else:
                item["value"] = settings[item["name"]]
    if secrets:
        tab["credentials"] = secrets
    for node in list(nodes):
        if node["type"] == "inject":
            node.update({"repeat": "", "crontab": ""})
            if start is not None:
                node["payload"] = start
            button = node["id"]
        if node["type"] == "delay" and node["pauseType"] == "delay":
            node.update({"timeout": "0.2"})
        if node["type"] == "debug":
            what = f"msg.{node['complete']}"
            wrap, post = "f" + node["id"][1:], "e" + node["id"][1:]
            nodes += [{"id": wrap, "type": "function", "z": tab["id"], "name": "", "outputs": 1, "x": 0, "y": 0, "wires": [[post]],
                       "func": f"return {{payload: {{from: {json.dumps(node['name'])}, got: {what}}}, headers: {{'content-type': 'application/json'}}}};"},
                      {"id": post, "type": "http request", "z": tab["id"], "name": "", "method": "POST", "ret": "txt", "url": HERE + "/collect",
                       "x": 0, "y": 0, "wires": [[]]}]
            for other in nodes:
                for output in other.get("wires", []):
                    if node["id"] in output:
                        output.append(wrap)
    results.clear(), asked.clear()
    call("/flows", [])       # so that no secret of the test before is left
    call("/flows", nodes)
    time.sleep(1)
    call("/inject/" + button)
    want = expected if isinstance(expected, int) else len(expected)
    for _ in range(300):
        if len(results) >= want:
            break
        time.sleep(0.1)
    time.sleep(0.5)
    return {item["from"]: item["got"] for item in results}, [dict(item) for item in asked]


if __name__ == "__main__":
    server = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), StandIn)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    ready()
    failed = 0
    for test in cases.TESTS:
        try:
            test(run)
            print("ok  ", test.__name__)
        except Exception as error:   # one failure must not hide the others
            failed += 1
            print("FAIL", test.__name__, type(error).__name__, error, "| outputs:", json.dumps(results, ensure_ascii=False)[:900], "| asked:", json.dumps([a["path"] for a in asked])[:400])
    raise SystemExit(failed)
