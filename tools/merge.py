"""Add one audited day to news.json. Usage: merge.py [folder with today.json, audit.json and news.json]"""
import json, os, re, sys
from datetime import date
os.chdir(sys.argv[1] if len(sys.argv) > 1 else ".")
load = lambda name: json.load(open(name, encoding="utf-8"))
old, new, audit = load("news.json"), load("today.json"), load("audit.json")
BEATS = {"Attackers using AI", "Attacks on AI systems", "AI-found vulnerability"}
LEVELS = {"Confirmed", "Likely", "Unverified"}
day, items, changes = new["day"], new["items"], new.get("changes", [])
known = {i["id"]: i for i in old["items"]}
bad = []
def sources(where, s):
    if not s or not all(x.get("n") and re.match(r"https://\S+$", x.get("u", "")) for x in s):
        bad.append(f"{where}: needs sources with n and an https u")
date.fromisoformat(day["date"])
if day["date"] <= max(d["date"] for d in old["days"]): bad.append("this day is already on the page")
if day["n"] != (date.fromisoformat(day["date"]) - date(2026, 12, 18)).days + 1: bad.append("wrong day number")
for k in ("headline", "lead", "minute"):
    if not day.get(k): bad.append(f"day.{k} is missing")
for u in day.get("updates", []):
    if u["id"] not in known: bad.append(f"update to unknown {u['id']}")
    sources(u["id"], u.get("sources"))
for i in items:
    if not re.fullmatch(r"AIH-\d{4}", i["id"]) or i["id"] in known: bad.append(f"{i['id']}: bad or used ID")
    for k in ("title", "what", "impact", "defend", "reported", "kind"):
        if not i.get(k): bad.append(f"{i['id']}: {k} is missing")
    if i.get("beat") not in BEATS: bad.append(f"{i['id']}: beat")
    if i.get("level") not in LEVELS: bad.append(f"{i['id']}: level")
    sources(i["id"], i.get("sources"))
# The audit must cover every source of every entry, in two separate passes, plus a final read.
need = {(e["id"], s["u"]) for e in items + changes + day.get("updates", []) for s in e.get("sources") or []}
for n in ("pass1", "pass2"):
    rows = audit.get(n, [])
    done = {(c.get("id"), c.get("url")) for c in rows if c.get("ok") is True and c.get("claim") and c.get("says")}
    bad += [f"{n}: {i} not checked against {u}" for i, u in sorted(need - done)]
    bad += [f"{n}: still open: {c.get('id')} {c.get('claim')}" for c in rows if c.get("ok") is not True]
if audit.get("pass3") != "clean": bad.append("pass3 is not clean")
block = ["Not disclosed", "None found", *filter(None, os.environ.get("NEWS_BLOCK", "").split(","))]
bad += [f"blocked text: {w}" for w in block if w in json.dumps(new, ensure_ascii=False)]
for c in changes:
    if c["id"] not in known: bad.append(f"change to unknown {c['id']}")
    if c.get("level") and c["level"] not in LEVELS: bad.append(f"{c['id']}: level")
if bad: sys.exit("NOT MERGED\n" + "\n".join(bad))
for i in items: i["day"] = i["updated"] = day["date"]
for c in changes:
    item = known[c["id"]]
    item.update({k: v for k, v in c.items() if k in ("title", "level", "impact", "response", "target", "actor", "by", "ai", "how", "what")})
    item.setdefault("log", []).append({"d": day["date"], "t": c["t"]})
    item["sources"] += [s for s in c.get("sources", []) if s["u"] not in {x["u"] for x in item["sources"]}]
    item["updated"] = day["date"]
line = lambda o: json.dumps(o, ensure_ascii=False)
open("news.json", "w", encoding="utf-8").write('{"days":[\n' + ",\n".join(map(line, old["days"] + [day])) + '\n],"items":[\n' + ",\n".join(map(line, old["items"] + items)) + "\n]}\n")
print("merged:", len(old["days"]) + 1, "days,", len(old["items"]) + len(items), "incidents")
