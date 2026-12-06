#!/usr/bin/env python3
"""Build index.html from ./data/*.csv and ./template.html.

Reads the CSVs, computes every number, and writes ONE self-contained index.html
(CSS, JS and data inlined; no runtime fetch; no local paths). Run: python3 build.py
Independent analysis. Not affiliated with Notion.
"""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"

TOOLS = ["Notion", "Jira", "Confluence", "Trello", "Asana"]
PARTIAL = "2026-11"            # last Trends row: partial month, excluded everywhere
NOTION_WIKI_START = "2021-07"  # unexplained jump in 2021-07; Notion series starts there
LOW_N = 40                     # months with fewer reviews are low confidence
SO_YEARS = [2023, 2024, 2025]
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Stack Overflow Developer Survey. Source: github.com/StackExchange/Survey,
# packages/archive/<year>/json/technology.json, key OfficeStackAsync.
#   "prof" = dataset OfficeStackAsync_prof (professional developers)
#   "all"  = dataset OfficeStackAsync      (all respondents)
# pct = the archive's own "percent" field rounded half-up to 0.1; count = respondents who
# selected the tool; n = respondents to the question. Verified against the archive while
# authoring: the "prof" percentages equal the table supplied in the brief exactly.
# (Dividing counts gives 35.2 for Confluence 2024 and 4.8 for Asana 2024; the archive's
# percent field gives 35.3 and 4.9. The page uses the archive's percent field.)
SO_RAW = {
    "all": {
        "n": {2023: 71878, 2024: 49931, 2025: 30065},
        "count": {"Notion": {2023: 12793, 2024: 9082, 2025: 4957}, "Jira": {2023: 37642, 2024: 25677, 2025: 13954},
                  "Confluence": {2023: 24551, 2024: 15779, 2025: 9853}, "Trello": {2023: 13919, 2024: 9486, 2025: 4125},
                  "Asana": {2023: 3624, 2024: 2323, 2025: 1312}},
        "pct": {"Notion": {2023: 17.8, 2024: 18.2, 2025: 16.5}, "Jira": {2023: 52.4, 2024: 51.4, 2025: 46.4},
                "Confluence": {2023: 34.2, 2024: 31.6, 2025: 32.8}, "Trello": {2023: 19.4, 2024: 19.0, 2025: 13.7},
                "Asana": {2023: 5.0, 2024: 4.7, 2025: 4.4}},
    },
    "prof": {
        "n": {2023: 58928, 2024: 40103, 2025: 23683},
        "count": {"Notion": {2023: 10508, 2024: 7271, 2025: 4084}, "Jira": {2023: 34195, 2024: 23052, 2025: 12345},
                  "Confluence": {2023: 22235, 2024: 14136, 2025: 8641}, "Trello": {2023: 11241, 2024: 7588, 2025: 3301},
                  "Asana": {2023: 3103, 2024: 1943, 2025: 1057}},
        "pct": {"Notion": {2023: 17.8, 2024: 18.1, 2025: 17.2}, "Jira": {2023: 58.0, 2024: 57.5, 2025: 52.1},
                "Confluence": {2023: 37.7, 2024: 35.3, 2025: 36.5}, "Trello": {2023: 19.1, 2024: 18.9, 2025: 13.9},
                "Asana": {2023: 5.3, 2024: 4.9, 2025: 4.5}},
    },
}
BRIEF_PROF = {"Notion": [17.8, 18.1, 17.2], "Jira": [58.0, 57.5, 52.1], "Confluence": [37.7, 35.3, 36.5],
              "Trello": [19.1, 18.9, 13.9], "Asana": [5.3, 4.9, 4.5]}
for _t in TOOLS:  # table in the brief must equal the embedded professional-developer table
    assert [SO_RAW["prof"]["pct"][_t][y] for y in SO_YEARS] == BRIEF_PROF[_t], _t


def read(name):
    return (DATA / name).read_text(encoding="utf-8-sig")


def rows(name):
    return list(csv.DictReader(read(name).splitlines()))


def mean(a):
    return sum(a) / len(a)


def mlabel(ym):
    return f"{MON[int(ym[5:7]) - 1]} {ym[:4]}"


def signed(x, nd=0):
    return ("+" if x >= 0 else "−") + f"{abs(x):.{nd}f}"


# ---------- Google Trends ----------
trows = [r for r in rows("google_trends_us_5y.csv") if r["Time"][:7] != PARTIAL]
t_months = [r["Time"][:7] for r in trows]
t_series = {t: [int(r["Asana, Inc." if t == "Asana" else t]) for r in trows] for t in TOOLS}
last_complete = t_months[-1]
cut = int(last_complete[5:7])


def tavg(tool, pred):
    return mean([v for m, v in zip(t_months, t_series[tool]) if pred(m)])


annual = {t: {str(y): tavg(t, lambda m, y=y: m[:4] == str(y)) for y in range(2022, 2026)} for t in TOOLS}
ymeta = {t: {str(y): {"avg": tavg(t, lambda m, y=y: m[:4] == str(y)),
                      "n": sum(1 for m in t_months if m[:4] == str(y))} for y in range(2021, 2027)} for t in TOOLS}
base = {t: annual[t]["2023"] for t in TOOLS}
t_idx = {t: [v / base[t] * 100 for v in t_series[t]] for t in TOOLS}
know_chg = {t: (annual[t]["2025"] / annual[t]["2023"] - 1) * 100 for t in TOOLS}
season = {}
for t in TOOLS:
    jan = [v for m, v in zip(t_months, t_series[t]) if m[5:7] == "01"]
    oth = [v for m, v in zip(t_months, t_series[t]) if m[5:7] != "01"]
    season[t] = {"jan": mean(jan), "other": mean(oth), "nJan": len(jan), "nOther": len(oth),
                 "ratio": mean(jan) / mean(oth)}
n_series = t_series["Notion"]
peak_i = max(range(len(n_series)), key=lambda i: n_series[i])
prev_i = t_months.index("2025-" + last_complete[5:7])
all_down_latest = all(t_series[t][-1] < t_series[t][prev_i] for t in TOOLS)

# ---------- Wikipedia (secondary) ----------
wrows = rows("wikipedia_pageviews_monthly.csv")
w_months = [r["month"] for r in wrows]
w_series = {
    "Notion": [(int(r["Notion_(productivity_software)"]) if r["Notion_(productivity_software)"] and r["month"] >= NOTION_WIKI_START else None) for r in wrows],
    "Jira": [int(r["Jira_(software)"]) if r["Jira_(software)"] else None for r in wrows],
}
w_base = {t: mean([v for m, v in zip(w_months, w_series[t]) if m[:4] == "2023" and v is not None]) for t in w_series}
w_idx = {t: [None if v is None else v / w_base[t] * 100 for v in w_series[t]] for t in w_series}
w_chg = {t: (mean([v for m, v in zip(w_months, w_series[t]) if m[:4] == "2025" and v is not None]) / w_base[t] - 1) * 100 for t in w_series}

# ---------- Stack Overflow derived ----------
so = {}
for k, d in SO_RAW.items():
    so[k] = {
        "n": d["n"], "count": d["count"], "pct": d["pct"],
        "idx": {t: {y: d["pct"][t][y] / d["pct"][t][2023] * 100 for y in SO_YEARS} for t in TOOLS},
        "pp": {t: d["pct"][t][2025] - d["pct"][t][2023] for t in TOOLS},
        "rel": {t: (d["pct"][t][2025] / d["pct"][t][2023] - 1) * 100 for t in TOOLS},
    }
attn_idx_2025 = annual["Notion"]["2025"] / base["Notion"] * 100
use_idx_2025 = so["prof"]["idx"]["Notion"][2025]

# ---------- App Store ----------
summ = {r["group"]: r for r in rows("appstore_review_summary.csv")}
allr = summ["all_reviews_2026-02-22_to_2026-11-16"]
ALL_N, ALL_AVG, ALL_LOW = int(allr["n"]), float(allr["avg_rating"]), int(allr["pct_1_2_star"])
months = []
for r in rows("appstore_reviews_by_month.csv"):
    n = int(r["n"])
    months.append({"m": r["month"][:7], "label": r["month"], "n": n, "avg": float(r["avg_rating"]),
                   "low": int(r["pct_1_2_star"]), "ai": int(r["reviews_mentioning_ai"]), "lowN": n < LOW_N})


def theme(key, name, cmp_key=None):
    r = summ[key]
    n = int(r["n"])
    d = {"key": key, "name": name, "n": n, "avg": float(r["avg_rating"]), "low": int(r["pct_1_2_star"]),
         "share": n / ALL_N * 100, "cmp": None}
    if cmp_key:
        c = summ[cmp_key]
        d["cmp"] = {"n": int(c["n"]), "avg": float(c["avg_rating"]), "low": int(c["pct_1_2_star"])}
    return d


themes = [theme("mentions_performance_or_bugs", "Performance / bugs", "no_performance_mention"),
          theme("mentions_ai", "AI", "no_ai_mention"),
          theme("mentions_ui_navigation", "UI / navigation"),
          theme("mentions_price", "Price")]
T = {t["key"]: t for t in themes}
jun = next(m for m in months if m["m"] == "2026-06")
octm = next(m for m in months if m["m"] == "2026-10")
sums_ok = sum(m["n"] for m in months) == ALL_N
w_avg = sum(m["n"] * m["avg"] for m in months) / sum(m["n"] for m in months)
ai_ok = sum(m["ai"] for m in months) == T["mentions_ai"]["n"]

# ---------- traceable-number definitions (hover any figure) ----------
SRC_TR = "Google Trends, US, monthly (google_trends_us_5y.csv)"
SRC_SO = "Stack Overflow Developer Survey 2023–2025 (github.com/StackExchange/Survey, technology.json, key OfficeStackAsync)"
SRC_AP = "App Store aggregates, latest 500 US iPhone reviews (appstore_*.csv)"
SRC_WK = "English Wikipedia pageviews (wikipedia_pageviews_monthly.csv)"
defs = {
    "trend_idx": ["Search interest index", SRC_TR, "Relative search interest, 0–100, inside one query of five tools. 100 = the highest tool-month (Notion, " + mlabel(t_months[peak_i]) + "). It is not a count of searches."],
    "trend_avg": ["Yearly average", SRC_TR, "Mean of the complete monthly index values in that calendar year. The partial month " + mlabel(PARTIAL) + " is excluded."],
    "trend_chg": ["Change in yearly average", SRC_TR, "Percent change between the 2023 and 2025 yearly averages."],
    "idx2023": ["Indexed value", "Computed from the source above", "The series value divided by that tool's own 2023 average (search, views) or 2023 survey share, times 100."],
    "season": ["January vs other months", SRC_TR, "Mean index in Januaries compared with the mean in all other complete months, same tool."],
    "wiki_views": ["Wikipedia page views", SRC_WK, "Monthly views of the tool's English Wikipedia page. Secondary evidence: Jira's views fall too, which suggests a site-wide trend."],
    "so_pct": ["Survey share", SRC_SO, "Share of respondents who said they used the tool regularly in the past year (multiple answers allowed)."],
    "so_n": ["Survey sample size", SRC_SO, "Respondents to the question that year, for the selected group (professional developers or all respondents)."],
    "so_chg": ["Survey change", SRC_SO, "Difference between the 2025 and 2023 shares, in percentage points (pp); relative change is shown where noted."],
    "app_avg": ["Average star rating", SRC_AP, "Mean star rating of the reviews posted that month, among the latest 500 US iPhone reviews (22 Feb – 16 Nov 2026)."],
    "app_n": ["Reviews in month (n)", SRC_AP, "Number of those 500 reviews posted in the month. Months under " + str(LOW_N) + " are low confidence."],
    "app_low": ["Share of 1–2 star reviews", SRC_AP, "Percent of the month's (or group's) reviews rated 1 or 2 stars."],
    "theme_share": ["Share of reviews mentioning the theme", SRC_AP, "Tagged reviews divided by all 500. A keyword tag means \"mentioned\", not \"complained about\"."],
    "theme_avg": ["Average rating of tagged reviews", SRC_AP, "Mean star rating of reviews carrying the keyword tag."],
    "gap": ["Gap in index points", "Computed from Google Trends and the survey", "Notion's 2025 search average and its 2025 survey share, each indexed to its own 2023 value = 100, subtracted."],
}


def fig(key, text):
    return f'<span class="fig" tabindex="0" data-def="{key}">{text}</span>'


# ---------- headlines (<= 15 words), one "so what" per section ----------
attn_chg = know_chg["Notion"]
use_rel = so["prof"]["rel"]["Notion"]
assert attn_chg > 5 and abs(use_rel) < 5 and octm["avg"] < jun["avg"], "headline wording assumes up / flat / down"
P, AI, PR = T["mentions_performance_or_bugs"], T["mentions_ai"], T["mentions_price"]
text = {
    "main": {"head": f"Notion search interest rose {fig('trend_chg', f'{attn_chg:.0f}%')}, developer use stayed flat, ratings fell: the layers disagree.",
             "so": "They cover different periods and populations, so this suggests a mismatch, not a cause."},
    "themes": {"head": f"Performance or bugs appear in {fig('theme_share', f'{P['share']:.0f}%')} of reviews and average {fig('theme_avg', f'{P['avg']:.2f}')} stars.",
               "so": f"Price appears in {fig('theme_share', f'{PR['share']:.0f}%')}, which suggests product experience is the bigger theme."},
    "decide": {"head": "Check your own activation and 7-day retention before choosing where to spend.",
               "so": "A rule of thumb from public data, not a forecast."},
    "limits": {"head": "What this data cannot tell you.", "so": "Treat it as a prompt to check your own funnel, not as an answer."},
}
for k, v in text.items():
    plain = re.sub(r"<[^>]+>", "", v["head"])
    assert len(plain.split()) <= 15, (k, plain, len(plain.split()))

facts = {
    "attnChg": attn_chg, "useRel": use_rel, "usePp": so["prof"]["pp"]["Notion"],
    "attnIdx25": attn_idx_2025, "useIdx25": use_idx_2025, "gap": attn_idx_2025 - use_idx_2025,
    "peak": {"m": t_months[peak_i], "v": n_series[peak_i]},
    "latest": {"m": last_complete, "v": n_series[-1]}, "latestPrev": n_series[prev_i], "allDownLatest": all_down_latest,
    "lowN": LOW_N, "cutMonth": cut, "jun": jun["avg"], "oct": octm["avg"], "allAvg": ALL_AVG, "allN": ALL_N, "allLow": ALL_LOW,
    "defaultMarker": "2026-03",
}

# ---------- coverage (what each layer actually has; computed, never typed) ----------
def months_between(a, z):
    ya, ma = int(a[:4]), int(a[5:7]); yz, mz = int(z[:4]), int(z[5:7])
    return (yz * 12 + mz) - (ya * 12 + ma) + 1


use_first, use_last = f"{min(SO_YEARS)}-01", f"{max(SO_YEARS)}-12"
like_first, like_last = months[0]["m"], months[-1]["m"]
like_full_last = months[-2]["m"] if months[-1]["m"] >= PARTIAL else months[-1]["m"]   # last month with a full month of reviews
know_first = t_months[0]
know_use = months_between(max(know_first, use_first), min(last_complete, use_last))
know_like = months_between(max(know_first, like_first), min(last_complete, like_full_last))
use_like = max(0, months_between(max(use_first, like_first), min(use_last, like_last)))
all_three = max(0, months_between(max(know_first, use_first, like_first), min(last_complete, use_last, like_last)))
assert all_three == 0 and use_like == 0, "coverage text assumes no three-way overlap; revisit if data changes"
coverage = {
    "know": {"from": know_first, "to": last_complete},
    "wiki": {"from": NOTION_WIKI_START, "to": w_months[-1]},
    "useYears": list(SO_YEARS), "useFrom": use_first, "useTo": use_last,
    "like": {"from": like_first, "to": like_last, "fullTo": like_full_last},
    "knowUse": know_use, "knowLike": know_like, "useLike": use_like, "allThree": all_three,
    "missingYears": [y for y in range(int(know_first[:4]), int(PARTIAL[:4]) + 1) if y not in SO_YEARS],
}
y0, y1 = min(SO_YEARS), max(SO_YEARS)
text["cov"] = {
    "head": "No period has search, survey and review data together.",
    "so": (f"Search interest runs {mlabel(know_first)} to {mlabel(last_complete)}. The survey has {y0}\u2013{y1} only. "
             f"App Store reviews run {mlabel(like_first[:7])} to {mlabel(like_full_last)} (plus part of {mlabel(like_last)}). "
             f"Search and survey overlap for {know_use} months, search and reviews for {know_like} months, survey and reviews for none, so the layers are read side by side, not matched month to month."),
}

# ---------- Stack Overflow 2022 / 2026 releases: checked, deliberately not plotted ----------
from decimal import Decimal, ROUND_HALF_UP
_d22 = json.loads((DATA / "so_raw" / "technology_2022.json").read_text(encoding="utf-8"))["OfficeStackAsync"]["datasets"]["OfficeStackAsync_prof"]["data"]
p22 = {r["response"]: float((Decimal(str(r["percent"])) * 100).quantize(Decimal("0.1"), ROUND_HALF_UP)) for r in _d22}
_d26 = json.loads((DATA / "so_raw" / "technology_2026.json").read_text(encoding="utf-8"))
assert "OfficeStackAsync" not in _d26 and "KnowMgmt" in _d26, "2026 technology file changed; re-check"
text["cov"]["checked"] = (
    f"Also checked, not plotted: the 2022 survey has a similar question, but Trello reads {p22['Trello']:.1f}% in 2022 and "
    f"{SO_RAW['prof']['pct']['Trello'][2023]:.1f}% in 2023 while Notion moves from {p22['Notion']:.1f}% to "
    f"{SO_RAW['prof']['pct']['Notion'][2023]:.1f}%, so it is not joined to the series. "
    "The 2026 technology file does not include this question; it asks about knowledge-management platforms instead.")

# ---------- downloads (raw CSVs; the SO table is written for completeness) ----------
so_name = "stackoverflow_survey_collab_tools.csv"
lines = ["group,year,n_respondents," + ",".join(TOOLS)]
for g in ("prof", "all"):
    for y in SO_YEARS:
        lines.append(f"{'professional_developers' if g == 'prof' else 'all_respondents'},{y},{SO_RAW[g]['n'][y]}," + ",".join(str(SO_RAW[g]['pct'][t][y]) for t in TOOLS))
(DATA / so_name).write_text("\n".join(lines) + "\n", encoding="utf-8")
raw = {n: read(n) for n in ["google_trends_us_5y.csv", "wikipedia_pageviews_monthly.csv",
                              "appstore_review_summary.csv", "appstore_reviews_by_month.csv", so_name]}

payload = {
    "tools": TOOLS, "partial": PARTIAL, "wikiStart": NOTION_WIKI_START,
    "trends": {"months": t_months, "series": t_series, "idx": t_idx},
    "annual": annual, "ymeta": ymeta, "base": base, "knowChg": know_chg, "season": season,
    "wiki": {"months": w_months, "series": w_series, "idx": w_idx, "chg": w_chg},
    "so": so, "years": SO_YEARS,
    "app": {"months": months, "themes": themes, "all": {"n": ALL_N, "avg": ALL_AVG, "low": ALL_LOW}},
    "coverage": coverage, "facts": facts, "text": text, "defs": defs, "raw": raw,
    "checks": {"monthsSumTo500": sums_ok, "weightedAvg": round(w_avg, 2), "aiSumOk": ai_ok},
}
blob = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
tpl = (ROOT / "template.html").read_text(encoding="utf-8")
assert "/*DATA*/null" in tpl
out = tpl.replace("/*DATA*/null", blob)
assert "/Users/" not in out and "file://" not in out, "local path leaked into output"
(ROOT / "index.html").write_text(out, encoding="utf-8")
print("wrote index.html", len(out), "bytes")
for k, v in text.items():
    plain = re.sub(r"<[^>]+>", "", v["head"])
    print(f"[{k}] {plain}  ({len(plain.split())} words)\n      {re.sub(r'<[^>]+>', '', v['so'])}")
if not (sums_ok and ai_ok and abs(w_avg - ALL_AVG) < 0.01):
    sys.exit("integrity check failed")
