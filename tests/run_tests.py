#!/usr/bin/env python3
"""Self-check for scripts/yad2.py. Run: python tests/run_tests.py (no installs, no network)."""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLI = [sys.executable, "-I", str(ROOT / "scripts" / "yad2.py")]
fails = []

def run(*args, state):
    p = subprocess.run(CLI + ["--state-dir", str(state)] + list(args), capture_output=True, text=True, encoding="utf-8")
    return p.returncode, json.loads(p.stdout)

def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond: fails.append(name)

with tempfile.TemporaryDirectory() as d:
    d = Path(d); state = d / "state"; item = d / "sofa"; (item / "photos").mkdir(parents=True)
    for i, n in enumerate(["front", "side", "scratch"]):
        (item / "photos" / f"{n}.jpg").write_bytes(b"\xff\xd8fake-jpeg-" + bytes([i]))
    listing = json.loads((ROOT / "assets/listing.example.json").read_text(encoding="utf-8"))
    lf = item / "listing.json"
    def save(l): lf.write_text(json.dumps(l, ensure_ascii=False), encoding="utf-8")
    save(listing)

    rc, r = run("listing", "validate", "--file", str(lf), state=state)
    check("example listing is valid", rc == 0 and r["result"]["valid"])

    bad = dict(listing, description=listing["description"] + "\nלפרטים 050-1234567")
    save(bad); rc, r = run("listing", "validate", "--file", str(lf), state=state)
    check("phone in description rejected", rc == 1 and r["code"] == "LISTING_INVALID")

    bad = dict(listing, photos_are_own=False); save(bad)
    rc, r = run("listing", "validate", "--file", str(lf), state=state)
    check("non-owner photos rejected", rc == 1)

    bad = dict(listing, facts={"brand": "IKEA"}); save(bad)
    rc, r = run("listing", "validate", "--file", str(lf), state=state)
    check("missing defects field rejected", rc == 1)

    bad = dict(listing, description="ספה אפורה במצב טוב"); save(bad)
    rc, r = run("listing", "validate", "--file", str(lf), state=state)
    check("unmentioned defect warned", rc == 0 and any("defect" in w for w in r["result"]["warnings"]))

    bad = dict(listing, photos=["photos/missing.jpg"]); save(bad)
    rc, r = run("listing", "validate", "--file", str(lf), state=state)
    check("missing photo rejected", rc == 1)

    bad = dict(listing, price_ils="900"); save(bad)
    rc, r = run("listing", "validate", "--file", str(lf), state=state)
    check("price as text rejected", rc == 1)

    rc, r = run("price", "--comps", str(ROOT / "assets/comps.example.json"), "--condition", "used_good", state=state)
    res = r["result"]
    check("price uses same-condition comps", rc == 0 and res["same_condition_only"] and res["comps_used"] == 3)
    check("price median 950", res["median"] == 950)
    check("suggested < quick < ... order", res["quick_sale_price"] < res["suggested_list_price"])

    comps = {"comps": [{"price": p} for p in (500, 520, 480, 510, 5000)]}
    cf = d / "comps.json"; cf.write_text(json.dumps(comps))
    rc, r = run("price", "--comps", str(cf), state=state)
    check("outlier 5000 dropped", 5000 in r["result"]["outliers_dropped"] and r["result"]["median"] == 505)

    save(listing)
    rc, r = run("op", "prepare", "--listing", str(lf), "--intent", "sell sofa", state=state)
    op = r["result"]["operation_id"]
    check("prepare ok", rc == 0)

    rc, r = run("op", "prepare", "--listing", str(lf), "--intent", "again", state=state)
    check("duplicate blocked", rc == 1 and r["code"] == "DUPLICATE_ITEM")

    shuffled = dict(listing, photos=list(reversed(listing["photos"]))); save(shuffled)
    rc, r = run("op", "prepare", "--listing", str(lf), "--intent", "reordered", state=state)
    check("reordered photos still duplicate", rc == 1 and r["code"] == "DUPLICATE_ITEM")

    rc, r = run("op", "set", "--id", op, "--status", "published", "--url", "https://www.yad2.co.il/item/x", state=state)
    check("cannot jump prepared -> published", rc == 1 and r["code"] == "BAD_TRANSITION")
    run("op", "set", "--id", op, "--status", "submitting", state=state)
    rc, r = run("op", "set", "--id", op, "--status", "published", state=state)
    check("published needs URL", rc == 1 and r["code"] == "URL_REQUIRED")
    rc, r = run("op", "set", "--id", op, "--status", "published", "--url", "https://evil.example/x", state=state)
    check("non-yad2 URL rejected", rc == 1)
    rc, r = run("op", "set", "--id", op, "--status", "published", "--url", "https://www.yad2.co.il/item/abc123", state=state)
    check("published with URL", rc == 0 and r["result"]["status"] == "published")
    rc, r = run("op", "list", state=state)
    check("op list shows it", rc == 0 and r["result"][0]["url"].endswith("abc123"))

    run("op", "set", "--id", op, "--status", "withdrawn", state=state)
    save(listing)
    rc, r = run("op", "prepare", "--listing", str(lf), "--intent", "relist", state=state)
    check("relist allowed after withdrawn", rc == 0)

    run("declutter", "add", "--item", "baby stroller", state=state)
    run("declutter", "add", "--item", "old monitor", state=state)
    run("declutter", "done", "--id", "1", state=state)
    rc, r = run("declutter", "list", state=state)
    check("declutter list hides done items", [i["item"] for i in r["result"]] == ["old monitor"])

    mode = oct((state / "declutter.json").stat().st_mode & 0o777)
    check("state files are private (0600)", mode == "0o600" or sys.platform == "win32")  # no POSIX modes on Windows

print(f"\n{len(fails)} failed" if fails else "\nall passed")
sys.exit(1 if fails else 0)
