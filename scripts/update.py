"""Fetch new ACT swim-site results and rainfall, then rebuild index.html.

Uses only the Python standard library. Run: python scripts/update.py
History is kept in data/, so results stay on the page if a source drops them.
"""
import csv, datetime as dt, html, json, re, statistics, sys, time, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PORTAL = "https://www.data.act.gov.au"
BOM = "https://www.bom.gov.au/waterdata/services"
NOW = dt.datetime.now(dt.timezone.utc)
AEST = dt.timezone(dt.timedelta(hours=10))
# A rain day ends at 9 am AEST. Allow an hour for gauges to report.
LAST_RAIN_DAY = (NOW.astimezone(AEST) - dt.timedelta(hours=10)).date()
RAIN_LOOKBACK = 45  # days re-read each run, so late gauge corrections are picked up
CFG = json.loads((ROOT / "data/config.json").read_text())
SITES, GAUGES = CFG["sites"], CFG["gauges"]
# Rainfall series: one per site, except where sites share one (Lake Burley Griffin).
SERIES = {s.get("rain", s["name"]): s["gauges"] for s in SITES.values()}


def warn(msg):
    print(f"::warning::{msg}")


def get(url, params=None, tries=4):
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "infiniteworld-updater (github.com/TimeScience/infiniteworld)"})
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.load(r)
        except Exception as e:
            if i == tries - 1:
                raise
            print(f"retry {i + 1}: {e}")
            time.sleep(10 * (i + 1))


# ---------- water quality ----------
def load_readings():
    with open(ROOT / "data/readings.csv", newline="") as f:
        return {(r["date"], r["site_id"]): r for r in csv.DictReader(f)}


def update_readings():
    old = load_readings()
    new = dict(old)
    # Each season is a new dataset, so look them up by name instead of by id.
    cat = get(f"{PORTAL}/api/catalog/v1", {"q": "lakes rivers compliance", "only": "dataset", "limit": 100, "domains": "www.data.act.gov.au"})
    found = {r["resource"]["id"]: r["resource"]["name"] for r in cat["results"] if re.search(r"Lakes and Rivers.*Compliance", r["resource"]["name"])}
    if not found:
        raise SystemExit("No water quality datasets found: the portal may have changed.")
    fetched, unknown = 0, set()
    for id_, name in sorted(found.items(), key=lambda x: x[1]):
        for r in get(f"{PORTAL}/resource/{id_}.json", {"$limit": 50000}):
            m = re.fullmatch(r"([<>]?)\s*([\d,]+(?:\.\d+)?)", str(r.get("micro_result", "")).strip())
            if not m:  # NS, ND, NR or a future date
                continue
            fetched += 1
            date, site = r["date"][:10], r["site"]
            if date > NOW.astimezone(AEST).date().isoformat():
                warn(f"Skipped a result dated in the future: {site} {date}")
                continue
            if site not in SITES:
                unknown.add(f"{site} ({r.get('name')})")
                continue
            new[date, site] = {"date": date, "site_id": site, "qualifier": m[1], "value": f"{float(m[2].replace(',', '')):.10g}", "act_pass": r.get("micro_compliance", "")}
    if unknown:
        warn("Sites not in data/config.json were skipped: " + ", ".join(sorted(unknown)))
    if fetched < 1000:
        raise SystemExit(f"Only {fetched} results came back from the portal. Stopping without changes.")
    rows = [new[k] for k in sorted(new)]
    print(f"Readings: {len(rows)} ({len(rows) - len(old)} new, {sum(old[k] != new[k] for k in old)} corrected), latest {rows[-1]['date']}")
    return rows


# ---------- rainfall ----------
def rain_from_bom(start, end):
    out, ids = {}, {v: k for k, v in GAUGES.items()}
    todo = list(ids)
    for i in range(0, len(todo), 12):
        for s in get(BOM, {"service": "kisters", "type": "queryServices", "datasource": 0, "request": "getTimeseriesValues", "format": "json",
                           "ts_id": ",".join(todo[i:i + 12]), "from": start.isoformat(), "to": (end + dt.timedelta(days=1)).isoformat(),
                           "returnfields": "Timestamp,Value"}):
            for t, v in s.get("data", []):
                if v is not None:
                    out.setdefault(t[:10], {})[ids[str(s["ts_id"])]] = float(v)
    return out


def rain_from_portal(start):
    out = {}
    for r in get(f"{PORTAL}/resource/rrtm-7wr6.json", {"$where": f"variablename='Rainfall' and datetimeaest>='{start}'", "$limit": 50000}):
        if r["siteid"] in GAUGES and "value" in r:
            out.setdefault(r["datetimeaest"][:10], {})[r["siteid"]] = float(r["value"])
    return out


def update_rain():
    names = list(SERIES)
    with open(ROOT / "data/rain.csv", newline="") as f:
        rain = {r["date"]: r for r in csv.DictReader(f)}
    start = min(dt.date.fromisoformat(max(rain)), LAST_RAIN_DAY) - dt.timedelta(days=RAIN_LOOKBACK)
    got, ok = {}, set()
    for label, fn in (("ACT portal", lambda: rain_from_portal(start)), ("BOM", lambda: rain_from_bom(start, LAST_RAIN_DAY))):
        try:
            for d, v in fn().items():
                got.setdefault(d, {}).update(v)  # BOM values win where both exist
            ok.add(label)
        except Exception as e:
            warn(f"Rainfall from {label} failed: {e}")
    n = 0
    d = start
    while d <= LAST_RAIN_DAY:
        k = d.isoformat()
        d += dt.timedelta(days=1)
        v = got.get(k, {})
        if len(v) < 10:  # too few gauges to trust, so keep what is already stored
            continue
        act = statistics.median(v.values())
        row = {"date": k}
        for name, gauges in SERIES.items():
            near = [v[g] for g in gauges if g in v]
            row[name] = f"{statistics.median(near) if len(near) >= 2 else act:.2f}"
        row["ACT"] = f"{act:.2f}"
        old = rain.get(k)
        if old and "BOM" not in ok:  # the portal has fewer gauges, so only use it to fill gaps
            continue
        if old is None or any(abs(float(old[c]) - float(row[c])) > 0.011 for c in names + ["ACT"]):
            rain[k] = row
            n += 1
    days = sorted(rain)
    gap = (LAST_RAIN_DAY - dt.date.fromisoformat(days[-1])).days
    if gap > 7:
        warn(f"Rainfall is {gap} days behind.")
    missing = (dt.date.fromisoformat(days[-1]) - dt.date.fromisoformat(days[0])).days + 1 - len(days)
    if missing:
        raise SystemExit(f"{missing} days are missing from the rainfall record. Stopping without changes.")
    print(f"Rainfall: {n} days added or corrected, latest {days[-1]}")
    return [rain[k] for k in days], names + ["ACT"]


# ---------- page ----------
def season(date):
    y, m = int(date[:4]), int(date[5:7])
    y -= m < 7
    return y


def label(y):
    return f"{y}-{(y + 1) % 100:02d}"


def nice(d):
    d = dt.date.fromisoformat(d)
    return f"{d.day} {d:%B %Y}"


def build(readings, rain, cols):
    num = lambda x: "" if float(x) < 0.05 else f"{float(x):.1f}".removesuffix(".0")
    data = []
    for id_, s in sorted(SITES.items(), key=lambda x: (x[1]["water"], x[1]["name"])):
        data.append([s["name"], s["water"], " ".join(f"{r['date'][2:].replace('-', '')}:{r['qualifier']}{r['value']}:{r['act_pass'][:1]}" for r in readings if r["site_id"] == id_)])
    start, vals = {}, {c: {} for c in cols}
    for y in sorted({season(r["date"]) for r in readings}):
        part = [r for r in rain if f"{y}-08-15" <= r["date"] <= f"{y + 1}-05-05"]
        start[label(y)] = part[0]["date"]
        for c in cols:
            vals[c][label(y)] = ",".join(num(r[c]) for r in part)
    # Blue-green algae: kept in data/algae.csv and added by hand (neither source can be fetched automatically).
    with open(ROOT / "data/algae.csv", newline="") as f:
        algae = [a for a in csv.DictReader(f) if a["site_id"] in CFG["algae_sites"]]
    adata = []
    for id_, s in sorted(CFG["algae_sites"].items(), key=lambda x: (x[1]["water"], x[1]["name"])):
        adata.append([s["name"], s["water"], " ".join(f"{a['date'][2:].replace('-', '')}:{a['cells_per_mL']}:{a['nca_alert']}" for a in algae if a["site_id"] == id_)])
    lakes = {w: [s["name"] for s in SITES.values() if s["water"] == w and not s.get("manual")] or [w] for w in sorted({s["water"] for s in CFG["algae_sites"].values()})}
    start2, vals2 = {}, {w: {} for w in lakes}
    for y in sorted({season(a["date"]) for a in algae}):
        part = [r for r in rain if f"{y}-07-01" <= r["date"] <= f"{y + 1}-06-30"]
        if not part:
            continue
        start2[label(y)] = part[0]["date"]
        for w, cs in lakes.items():
            vals2[w][label(y)] = ",".join(num(statistics.median(float(r[c]) for c in cs)) for r in part)
    latest = {}
    for r in readings:
        # Lake Burley Griffin is added by hand, so it may be out of date: leave it out of the headline.
        if not SITES[r["site_id"]].get("manual"):
            latest[r["site_id"]] = r
    cur = season(readings[-1]["date"])
    latest = {k: r for k, r in latest.items() if season(r["date"]) == cur}
    over = [k for k, r in latest.items() if float(r["value"]) > 200 or (r["qualifier"] == ">" and float(r["value"]) >= 200)]
    dates = sorted(r["date"] for r in latest.values())
    when = nice(dates[-1]) if dates[0] == dates[-1] else f"{nice(dates[0])} to {nice(dates[-1])}"
    n = len(latest)
    names = [SITES[k]["name"] for k in sorted(over, key=lambda k: -float(latest[k]["value"]))]
    if over:
        head = f"{len(over)} of {n} ACT Government swim sites {'was' if len(over) == 1 else 'were'} over the limit at last test"
        listed = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
        text = f"{listed} exceeded 200 enterococci per 100 mL. "
    else:
        head = f"All {n} ACT Government swim sites were within the limit at last test"
        text = ""
    text += f"Latest tests: {when}."
    page = (ROOT / "scripts/template.html").read_text()
    for k, v in {"HEADLINE": html.escape(head), "SUMMARY": html.escape(text), "RESULTS_TO": nice(max(r["date"] for r in readings if not SITES[r["site_id"]].get("manual"))), "LBG_TO": nice(max(r["date"] for r in readings if SITES[r["site_id"]].get("manual"))), "RAIN_TO": nice(rain[-1]["date"]),
                 "DATA": json.dumps(data, separators=(",", ":")), "ALGAE": json.dumps(adata, separators=(",", ":")), "RAIN2": json.dumps({"start": start2, "v": vals2}, separators=(",", ":")), "RAIN": json.dumps({"start": start, "v": vals}, separators=(",", ":"))}.items():
        if "{{" + k + "}}" not in page:
            raise SystemExit(f"The template is missing {k}.")
        page = page.replace("{{" + k + "}}", v)
    return page


def write_csv(path, rows, cols):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    readings = update_readings()
    rain, cols = update_rain()
    page = build(readings, rain, cols)
    # Write only once everything has worked, so a failed run changes nothing.
    write_csv(ROOT / "data/readings.csv", readings, ["date", "site_id", "qualifier", "value", "act_pass"])
    write_csv(ROOT / "data/rain.csv", rain, ["date"] + cols)
    (ROOT / "index.html").write_text(page)
    print(f"Built index.html ({len(page):,} characters)")
