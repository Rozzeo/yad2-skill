#!/usr/bin/env python3
"""yad2 local helper: listing checks, price from comparables, operation log, declutter list.

It never talks to Yad2. The site work (search, forms, chat) happens in the user's
browser. This script keeps the facts honest and prevents duplicate listings.

  python yad2.py listing validate --file LISTING.json
  python yad2.py price --comps COMPS.json [--condition used_good]
  python yad2.py op prepare --listing LISTING.json --intent "sell sofa"
  python yad2.py op set --id OP_ID --status submitting|published|unknown|failed|withdrawn [--url URL]
  python yad2.py op status --id OP_ID
  python yad2.py op list
  python yad2.py declutter add --item "baby stroller" [--note "..."]
  python yad2.py declutter list
  python yad2.py declutter done --id N

Output: {"ok": true, "command": ..., "result": {...}} or {"ok": false, "code": ..., "details": {...}}, exit 1.
State: --state-dir, else $XDG_STATE_HOME/yad2, else ~/.local/state/yad2 (dirs 0700, files 0600).
"""

import argparse
import hashlib
import json
import os
import re
import statistics
import sys
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path

CONDITIONS = ["new", "like_new", "used_good", "used_fair", "needs_repair"]
CONDITION_HE = {"new": "חדש", "like_new": "כמו חדש", "used_good": "במצב טוב",
                "used_fair": "במצב סביר", "needs_repair": "דרוש תיקון"}
PHOTO_EXT = {".jpg", ".jpeg", ".png", ".webp", ".heic"}
CONTACT_RE = re.compile(r'(?:\+972|0)5\d[-\s]?\d{3}[-\s]?\d{4}|[\w.+-]+@[\w-]+\.[\w.]+|https?://|www\.', re.I)
OP_STATES = ["prepared", "submitting", "published", "unknown", "failed", "withdrawn"]
BLOCKING = {"prepared", "submitting", "published", "unknown"}


class Fail(Exception):
    def __init__(self, code, **details):
        super().__init__(code)
        self.code, self.details = code, details


def out(command, result):
    print(json.dumps({"ok": True, "command": command, "result": result}, ensure_ascii=False, indent=1))


# ---------- state ----------

def state_dir(arg):
    base = Path(arg) if arg else Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state")) / "yad2"
    base.mkdir(parents=True, exist_ok=True, mode=0o700)
    (base / "operations").mkdir(exist_ok=True, mode=0o700)
    return base


def write_json(path: Path, data):
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp-")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.flush()
        os.fsync(f.fileno())
    os.chmod(tmp, 0o600)
    os.replace(tmp, path)


def read_json(path: Path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise Fail("FILE_NOT_FOUND", path=str(path))
    except json.JSONDecodeError as e:
        raise Fail("BAD_JSON", path=str(path), error=str(e))


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---------- listing ----------

def validate_listing(data: dict, base_dir: Path):
    errors, warnings = [], []
    title = (data.get("title") or "").strip()
    desc = (data.get("description") or "").strip()

    if not 3 <= len(title) <= 60:
        (errors if not title else warnings).append("title: keep it 3–60 characters, brand + model + key feature")
    if not desc:
        errors.append("description: missing")
    if CONTACT_RE.search(title + " " + desc):
        errors.append("title/description contain a phone, email or link; Yad2 has its own contact fields")

    price = data.get("price_ils")
    if not isinstance(price, int) or price < 0:
        errors.append("price_ils: whole shekels, 0 or more (0 = giveaway)")

    cond = data.get("condition")
    if cond not in CONDITIONS:
        errors.append(f"condition: one of {CONDITIONS}")

    city = (data.get("city") or "").strip()
    if not city:
        errors.append("city: missing")
    if re.search(r'\d', city + " " + (data.get("area") or "")):
        warnings.append("city/area contains a number; publish city and neighborhood only, never a house number")

    photos = data.get("photos") or []
    if not photos:
        errors.append("photos: at least one real photo of this item")
    for p in photos:
        path = Path(p) if Path(p).is_absolute() else base_dir / p
        if not path.is_file():
            errors.append(f"photo not found: {p}")
        elif path.suffix.lower() not in PHOTO_EXT:
            errors.append(f"photo type not supported: {p}")
    if 0 < len(photos) < 3:
        warnings.append("fewer than 3 photos; listings with front, detail and label shots sell faster")
    if data.get("photos_are_own") is not True:
        errors.append("photos_are_own: must be true – only the owner's real photos of this exact item")

    facts = data.get("facts")
    if not isinstance(facts, dict) or "defects" not in facts:
        errors.append("facts.defects: required (use [] only after asking the owner)")
    else:
        for d in facts.get("defects") or []:
            words = [w for w in re.split(r'\s+', str(d)) if len(w) > 2]
            if words and not any(w in desc for w in words):
                warnings.append(f"defect not mentioned in description: {d}")
    unknown = data.get("unknown") or []
    if unknown:
        warnings.append(f"unknown facts – ask the owner or say 'not checked' in the text: {unknown}")

    return errors, warnings


def identity(data: dict, base_dir: Path):
    """Same photos (any order) = same item, so a retry can't create a duplicate."""
    hashes = []
    for p in data.get("photos") or []:
        path = Path(p) if Path(p).is_absolute() else base_dir / p
        if path.is_file():
            hashes.append(hashlib.sha256(path.read_bytes()).hexdigest())
    return hashlib.sha256("|".join(sorted(hashes)).encode()).hexdigest()[:24] if hashes else None


def preview(data: dict):
    return {
        "title": data.get("title"),
        "price": f'{data.get("price_ils")} ₪' + (" (negotiable)" if data.get("negotiable") else ""),
        "condition": CONDITION_HE.get(data.get("condition"), data.get("condition")),
        "location": ", ".join(x for x in [data.get("city"), data.get("area")] if x),
        "photos": len(data.get("photos") or []),
        "delivery": data.get("delivery", "pickup_only"),
        "description": data.get("description"),
        "paid_options": "none – decline any paid boost (הקפצה / מודעה מודגשת)",
    }


# ---------- price ----------

def nice(x, step):
    return int(round(x / step) * step)


def price_from_comps(comps: list, condition: str | None):
    prices = [c for c in comps if isinstance(c.get("price"), (int, float)) and c["price"] > 0]
    if not prices:
        raise Fail("NO_COMPS", hint="add at least 3 comparable listings with a price")
    pool = [c for c in prices if condition and c.get("condition") == condition]
    used_condition_filter = len(pool) >= 3
    pool = pool if used_condition_filter else prices
    vals = sorted(c["price"] for c in pool)
    dropped = []
    if len(vals) >= 4:
        # Robust filter: far from the median by MAD *and* by ratio (under half or over double).
        m = statistics.median(vals)
        mad = statistics.median(abs(v - m) for v in vals) or 1
        far = lambda v: abs(v - m) > 3 * 1.4826 * mad and not (0.5 * m <= v <= 2 * m)
        dropped = [v for v in vals if far(v)]
        vals = [v for v in vals if not far(v)]
    med = statistics.median(vals)
    step = 10 if med < 500 else 50 if med < 3000 else 100
    return {
        "comps_used": len(vals),
        "outliers_dropped": dropped,
        "same_condition_only": used_condition_filter,
        "range": [min(vals), max(vals)],
        "median": med,
        "suggested_list_price": nice(med, step),
        "quick_sale_price": nice(med * 0.85, step),
        "lowest_to_accept_hint": nice(med * 0.75, step),
        "confidence": "low" if len(vals) < 3 else "medium" if len(vals) < 6 else "good",
        "note": "Asking prices, not sale prices. Owner decides the final price.",
    }


# ---------- commands ----------

def cmd_listing_validate(a):
    data = read_json(a.file)
    errors, warnings = validate_listing(data, Path(a.file).resolve().parent)
    if errors:
        raise Fail("LISTING_INVALID", errors=errors, warnings=warnings)
    out("listing validate", {"valid": True, "warnings": warnings, "preview": preview(data)})


def cmd_price(a):
    comps = read_json(a.comps)
    if isinstance(comps, dict):
        comps = comps.get("comps", [])
    out("price", price_from_comps(comps, a.condition))


def ops(sd):
    for f in sorted((sd / "operations").glob("*.json")):
        yield read_json(f)


def cmd_op_prepare(a):
    sd = state_dir(a.state_dir)
    data = read_json(a.listing)
    base = Path(a.listing).resolve().parent
    errors, warnings = validate_listing(data, base)
    if errors:
        raise Fail("LISTING_INVALID", errors=errors, warnings=warnings)
    ident = identity(data, base)
    for op in ops(sd):
        if op["identity"] == ident and op["status"] in BLOCKING:
            raise Fail("DUPLICATE_ITEM", existing_operation=op["id"], status=op["status"], url=op.get("url"),
                       hint="Same photos as an earlier listing. Check 'המודעות שלי' and use op set on that operation.")
    op = {"id": str(uuid.uuid4()), "intent": a.intent, "identity": ident, "status": "prepared",
          "listing_file": str(Path(a.listing).resolve()), "preview": preview(data),
          "history": [{"at": now(), "status": "prepared"}], "url": None}
    write_json(sd / "operations" / f'{op["id"]}.json', op)
    out("op prepare", {"operation_id": op["id"], "warnings": warnings, "preview": op["preview"],
                       "next": "Show the preview, get the owner's yes, fill the form, then op set --status submitting"})


def load_op(sd, op_id):
    path = sd / "operations" / f"{op_id}.json"
    if not path.exists():
        raise Fail("OPERATION_NOT_FOUND", id=op_id)
    return path, read_json(path)


ALLOWED = {"prepared": {"submitting", "failed"}, "submitting": {"published", "unknown", "failed"},
           "unknown": {"published", "failed"}, "published": {"withdrawn"}, "failed": {"prepared"},
           "withdrawn": set()}


def cmd_op_set(a):
    sd = state_dir(a.state_dir)
    path, op = load_op(sd, a.id)
    if a.status not in ALLOWED[op["status"]]:
        raise Fail("BAD_TRANSITION", current=op["status"], requested=a.status,
                   allowed=sorted(ALLOWED[op["status"]]))
    if a.status == "published":
        if not a.url or not re.match(r'^https://(www\.)?yad2\.co\.il/', a.url):
            raise Fail("URL_REQUIRED", hint="published needs the listing's https://www.yad2.co.il/... URL, read back from the site")
        op["url"] = a.url
    op["status"] = a.status
    op["history"].append({"at": now(), "status": a.status, **({"url": a.url} if a.url else {})})
    write_json(path, op)
    out("op set", {"operation_id": op["id"], "status": op["status"], "url": op["url"]})


def cmd_op_status(a):
    _, op = load_op(state_dir(a.state_dir), a.id)
    out("op status", op)


def cmd_op_list(a):
    out("op list", [{"id": o["id"], "status": o["status"], "title": o["preview"]["title"],
                     "price": o["preview"]["price"], "url": o.get("url"),
                     "updated": o["history"][-1]["at"]} for o in ops(state_dir(a.state_dir))])


def cmd_declutter(a):
    sd = state_dir(a.state_dir)
    path = sd / "declutter.json"
    items = read_json(path) if path.exists() else []
    if a.action == "add":
        if not a.item:
            raise Fail("ITEM_REQUIRED")
        items.append({"id": (max((i["id"] for i in items), default=0) + 1), "item": a.item,
                      "note": a.note, "added": now(), "done": False})
        write_json(path, items)
    elif a.action == "done":
        hit = [i for i in items if i["id"] == a.id]
        if not hit:
            raise Fail("ITEM_NOT_FOUND", id=a.id)
        hit[0]["done"] = True
        write_json(path, items)
    out(f"declutter {a.action}", [i for i in items if not i["done"]] if a.action == "list" else items)


def main(argv=None):
    for st in (sys.stdout, sys.stderr):  # Hebrew in JSON output; Windows pipes default to a legacy codepage
        if hasattr(st, "reconfigure"): st.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--state-dir")
    sub = ap.add_subparsers(dest="cmd", required=True)

    lp = sub.add_parser("listing").add_subparsers(dest="sub", required=True)
    v = lp.add_parser("validate"); v.add_argument("--file", required=True); v.set_defaults(fn=cmd_listing_validate)

    p = sub.add_parser("price"); p.add_argument("--comps", required=True)
    p.add_argument("--condition", choices=CONDITIONS); p.set_defaults(fn=cmd_price)

    op = sub.add_parser("op").add_subparsers(dest="sub", required=True)
    x = op.add_parser("prepare"); x.add_argument("--listing", required=True); x.add_argument("--intent", required=True)
    x.set_defaults(fn=cmd_op_prepare)
    x = op.add_parser("set"); x.add_argument("--id", required=True)
    x.add_argument("--status", required=True, choices=OP_STATES); x.add_argument("--url"); x.set_defaults(fn=cmd_op_set)
    x = op.add_parser("status"); x.add_argument("--id", required=True); x.set_defaults(fn=cmd_op_status)
    x = op.add_parser("list"); x.set_defaults(fn=cmd_op_list)

    d = sub.add_parser("declutter"); d.add_argument("action", choices=["add", "list", "done"])
    d.add_argument("--item"); d.add_argument("--note"); d.add_argument("--id", type=int); d.set_defaults(fn=cmd_declutter)

    a = ap.parse_args(argv)
    try:
        a.fn(a)
    except Fail as e:
        print(json.dumps({"ok": False, "code": e.code, "details": e.details}, ensure_ascii=False, indent=1))
        sys.exit(1)


if __name__ == "__main__":
    main()
