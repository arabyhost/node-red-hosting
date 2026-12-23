"""Builds the flows from the programs in src."""
import hashlib, json, pathlib
H = pathlib.Path(__file__).parent
def flow(slug, label, info, env, nodes):
    """nodes: (key, type, name, x, y, [[targets of output 1], …], extra)"""
    i = lambda k: hashlib.sha256((slug + k).encode()).hexdigest()[:16]
    out = [{"id": i("tab"), "type": "tab", "label": label, "disabled": False, "info": info,
            "env": [{"name": n, "value": v, "type": t} for n, v, t in env]}]
    for key, kind, name, x, y, wires, extra in nodes:
        node = {"id": i(key), "type": kind, "z": i("tab"), "name": name}
        node.update({k: ([i(x) for x in v] if k == "scope" and v else v) for k, v in extra.items()})
        node.update({"x": x, "y": y, "wires": [[i(t) for t in o] for o in wires]})
        out.append(node)
    (H / "flows" / f"{slug}.json").write_text(json.dumps(out, indent=4, ensure_ascii=False) + "\n", encoding="utf-8")
code = lambda path, outputs=1: {"func": (H / path).read_text(encoding="utf-8").rstrip("\n"), "outputs": outputs, "timeout": 0,
                                "noerr": 0, "initialize": "", "finalize": "", "libs": []}
ask = lambda method="GET": {"method": method, "ret": "obj", "paytoqs": "ignore", "url": "", "tls": "", "persist": False, "proxy": "",
                            "insecureHTTPParser": False, "authType": "", "senderr": False, "headers": []}
def inject(payload, repeat="", crontab="", kind="str"):
    return {"props": [{"p": "payload"}], "repeat": repeat, "crontab": crontab, "once": False, "onceDelay": 0.1, "topic": "",
            "payload": payload, "payloadType": kind}
show = {"active": True, "tosidebar": True, "console": False, "tostatus": False, "complete": "payload", "targetType": "msg",
        "statusVal": "", "statusType": "auto"}
note = {"info": ""}
def wait(kind, seconds=1, rate=1, units="second"):
    return {"pauseType": kind, "timeout": str(seconds), "timeoutUnits": "seconds", "rate": str(rate), "nbRateUnits": "1", "rateUnits": units,
            "randomFirst": "1", "randomLast": "5", "randomUnits": "seconds", "drop": False, "allowrate": False, "outputs": 1}
join = {"mode": "auto", "build": "object", "property": "payload", "propertyType": "msg", "key": "topic", "joiner": "\\n", "joinerType": "str",
        "useparts": False, "accumulate": False, "timeout": "", "count": "", "reduceRight": False, "reduceExp": "", "reduceInit": "",
        "reduceInitType": "", "reduceFixup": ""}

flow("cpanel-account-watch", "Hosting account",
     "Double-click this tab and fill CPANEL_HOST, CPANEL_USER and CPANEL_TOKEN (cPanel, Security, Manage API Tokens).",
     [("CPANEL_HOST", "server.example.com", "str"), ("CPANEL_USER", "", "str"), ("CPANEL_TOKEN", "", "cred"), ("WARN_PERCENT", "80", "num"),
      ("SSL_DAYS", "10", "num")], [
    ("n1", "comment", "1. Double-click the tab: server, cPanel username and API token", 260, 60, [], note),
    ("n2", "comment", "2. Connect the last node to your own mail, chat or phone alert", 260, 100, [], note),
    ("hour", "inject", "Every hour", 130, 180, [["ask4"]], inject("", "3600", kind="date")),
    ("ask4", "function", "Four questions", 310, 180, [["cpanel"]], code("src/ask.js")),
    ("cpanel", "http request", "cPanel", 480, 180, [["keep"]], ask()),
    ("keep", "function", "Keep the answer", 650, 180, [["join"]], code("src/keep.js")),
    ("join", "join", "All four", 310, 260, [["check"]], join),
    ("check", "function", "Anything to look at?", 500, 260, [["changed", "figures"]], code("src/check.js")),
    ("changed", "rbe", "Only when it changes", 720, 260, [["alert"]], {"func": "rbe", "gap": "", "start": "", "inout": "out", "septopics": False,
                                                                       "property": "payload", "topi": "topic"}),
    ("alert", "debug", "Alert", 910, 260, [], show),
    ("figures", "debug", "Figures", 700, 320, [], show | {"complete": "figures"})])

flow("domain-expiry-watch", "Domain expiry",
     "Put your domains in the first node, one in a line. DAYS is how early you want to know.",
     [("DAYS", "30", "num")], [
    ("n1", "comment", "Your domains are in the first node. DAYS in the tab is how early you want to know", 320, 60, [], note),
    ("day", "inject", "Every morning", 130, 140, [["names"]], inject("example.com\nnodered.org", crontab="00 08 * * *")),
    ("names", "function", "One by one", 310, 140, [["slow"]], code("src/domains.js")),
    ("slow", "delay", "One a second", 490, 140, [["rdap"]], wait("rate", 5, 1, "second")),
    ("rdap", "http request", "Ask the registry", 680, 140, [["read"]], ask()),
    ("read", "function", "When does it end?", 320, 220, [["join"]], code("src/expiry.js")),
    ("join", "join", "All together", 500, 220, [["soon"]], join),
    ("soon", "function", "Which ones soon?", 690, 220, [["alert", "all"]], code("src/soon.js")),
    ("alert", "debug", "Result", 880, 200, [], show),
    ("all", "debug", "Every domain", 900, 240, [], show | {"complete": "domains"})])
