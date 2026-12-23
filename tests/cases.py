import copy, time

REPLACE = {"'https://' + host + ':2083": "'http://' + host + ':{port}", "https://rdap.org": "{here}"}
USES = {"'https://' + host + ':2083": ["cpanel-account-watch"], "https://rdap.org": ["domain-expiry-watch"]}
ACCOUNT = {"CPANEL_HOST": "127.0.0.1", "CPANEL_USER": "demo", "CPANEL_TOKEN": "TESTTOKEN"}
GB = 1024 ** 3


def certificate(name, days):
    return {"servername": name, "certificate": {"not_after": int(time.time() + days * 86400 + 3600)}}


# The words cPanel 134 uses: some figures are text, and "no limit" is null or 0.
QUIET = {
    "ResourceUsage/get_usages": [{"id": "disk_usage", "usage": 5 * GB, "maximum": 20 * GB},
                                 {"id": "bandwidth", "usage": str(20 * GB), "maximum": str(200 * GB)},
                                 {"id": "email_accounts", "usage": "2", "maximum": None}],
    "Quota/get_quota_info": {"inodes_used": 12535, "inode_limit": 400000},
    "Email/list_pops_with_disk": [{"email": "info@example.com", "_diskused": "104857600", "_diskquota": "1073741824"},
                                  {"email": "sales@example.com", "_diskused": 5000, "_diskquota": 0}],
    "SSL/installed_hosts": [certificate("example.com", 60), certificate("shop.example.com", 45)],
}
now = copy.deepcopy(QUIET)


def date(days):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() + days * 86400 + 3600))


def answer(asked, _):
    path = asked["path"]
    if path.startswith("/domain/"):
        name = path[8:]
        if name == "free.example":
            return 404, {"errorCode": 404}
        days = {"soon.example": 12, "late.example": -3}.get(name, 200)
        return 200, {"events": [{"eventAction": "registration", "eventDate": date(-900)}, {"eventAction": "expiration", "eventDate": date(days)}],
                     "status": ["client hold"] if name == "held.example" else ["active"],
                     "entities": [{"roles": ["registrar"], "vcardArray": ["vcard", [["version", {}, "text", "4.0"], ["fn", {}, "text", "Some Registrar"]]]}]}
    if asked["key"] != "cpanel demo:TESTTOKEN":
        return 403, {}
    found = now[path.replace("/execute/", "")]
    return 200, {"status": 0, "errors": [found], "data": None} if isinstance(found, str) else {"status": 1, "errors": None, "data": found}


def an_account_with_nothing_wrong_is_quiet(run):
    out, asked = run("cpanel-account-watch", ACCOUNT, None, 2)
    assert out["Alert"] == "All good", out
    assert out["Figures"] == {"Disk space": "25%", "Bandwidth of the month": "10%", "Number of files": "3%", "Mailbox info@example.com": "10%"}, out
    assert sorted(one["path"] for one in asked) == sorted("/execute/" + name for name in QUIET)


def every_problem_is_named(run):
    now["ResourceUsage/get_usages"][0]["usage"] = 19 * GB
    now["Quota/get_quota_info"]["inodes_used"] = 350000
    now["Email/list_pops_with_disk"][0]["_diskused"] = "1073000000"
    now["SSL/installed_hosts"] = [certificate("example.com", 4), certificate("old.example.com", -2)]
    out, _ = run("cpanel-account-watch", ACCOUNT, None, 2)
    assert out["Alert"].split("\n") == ["Disk space is at 95%", "Number of files is at 88%", "Mailbox info@example.com is at 100%",
                                        "The certificate of example.com ends in 4 days", "The certificate of old.example.com has ended"], out
    now.update(copy.deepcopy(QUIET))


def a_feature_the_plan_does_not_have_is_left_out(run):
    now["Email/list_pops_with_disk"] = "You do not have the feature “popaccts”."
    out, _ = run("cpanel-account-watch", ACCOUNT, None, 2)
    assert out["Alert"] == "All good" and len(out["Figures"]) == 3, out
    now.update(copy.deepcopy(QUIET))


def a_refused_token_is_said_once(run):
    out, _ = run("cpanel-account-watch", ACCOUNT | {"CPANEL_TOKEN": "WRONG"}, None, 2)
    assert out["Alert"] == "cPanel did not accept the username or the API token", out
    assert "WRONG" not in str(out)


def nothing_is_asked_before_the_tab_is_filled(run):
    out, asked = run("cpanel-account-watch", {}, None, 0)
    assert not out and not asked, (out, asked)


def domains_that_need_something_come_first(run):
    out, asked = run("domain-expiry-watch", {}, "https://www.fine.example/page\nsoon.example, LATE.example\nheld.example\nfree.example\nsoon.example", 2)
    assert len(asked) == 5, asked
    lines = out["Result"].split("\n")
    assert lines[:2] == ["late.example ended 3 days ago", "soon.example ends in 12 days"], out
    assert "held.example status: client hold" in lines and any(line.startswith("free.example not registered") for line in lines) and len(lines) == 4, out
    assert {one["domain"]: one.get("registrar") for one in out["Every domain"]}["fine.example"] == "Some Registrar"


def a_real_registry_answers(run):
    out, _ = run("domain-expiry-watch", {}, None, 2, live=True)
    found = {one["domain"]: one for one in out["Every domain"]}
    assert found["example.com"]["ends"] > "2026" and found["nodered.org"]["registrar"], out


TESTS = [value for name, value in list(globals().items()) if callable(value) and name not in ("answer", "certificate", "date") and value.__module__ == __name__]
