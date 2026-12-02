"""Builds assets/stats.svg from your real GitHub data (runs in GitHub Actions).

Uses a token passed via GITHUB_TOKEN in the workflow environment.
Run locally for a layout test with fake numbers:  python scripts/generate_stats.py --mock
"""
import datetime as dt
import json
import os
import sys
import urllib.request

from svgkit import *  # noqa

LOGIN = os.environ.get("GITHUB_REPOSITORY_OWNER", "Oliveya-15")
OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "stats.svg")

QUERY = """
query($login:String!){ user(login:$login){
  followers{totalCount}
  repositories(ownerAffiliation:OWNER,isFork:false,first:100,privacy:PUBLIC){
    totalCount
    nodes{ stargazerCount languages(first:6,orderBy:{field:SIZE,direction:DESC}){ edges{ size node{ name color } } } }
  }
  contributionsCollection{ contributionCalendar{ totalContributions weeks{ contributionDays{ date contributionCount } } } }
}}"""


def fetch():
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if not token:
        raise RuntimeError("GITHUB_TOKEN is empty. Check GH_STATS_TOKEN in repository secrets and stats.yml.")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": "bearer " + token, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    if "errors" in payload or "data" not in payload or not payload["data"].get("user"):
        raise RuntimeError(f"GraphQL failed: {json.dumps(payload)}")
    u = payload["data"]["user"]
    repos = u["repositories"]["nodes"]
    langs = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            n = e["node"]
            langs.setdefault(n["name"], [0, n["color"] or "#888888"])[0] += e["size"]
    days = [d for w in u["contributionsCollection"]["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    today = dt.date.today().isoformat()
    days = [d for d in days if d["date"] <= today]
    cur = 0
    for d in reversed(days):
        if d["contributionCount"] > 0:
            cur += 1
        elif d["date"] == today:
            continue  # today may not have contributions yet
        else:
            break
    best = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] > 0 else 0
        best = max(best, run)
    return {
        "repos": u["repositories"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in repos),
        "followers": u["followers"]["totalCount"],
        "contribs": u["contributionsCollection"]["contributionCalendar"]["totalContributions"],
        "cur": cur, "best": best, "langs": langs,
    }


def render(d):
    W, H = 1200, 352
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" role="img" aria-label="GitHub stats">' % (W, H, W, H)]
    out.append("<defs>%s%s<filter id=\"bl\" x=\"-50%%\" y=\"-50%%\" width=\"200%%\" height=\"200%%\"><feGaussianBlur stdDeviation=\"60\"/></filter>"
               "<clipPath id=\"c\"><rect width=\"%d\" height=\"%d\" rx=\"28\"/></clipPath></defs>" %
               (gradient("g", AURORA), gradient("gv", [("0", TEAL), ("1", VIOLET)]), W, H))
    out.append(font_style())
    out.append('<g clip-path="url(#c)"><rect width="%d" height="%d" fill="%s"/>' % (W, H, BG))
    out.append('<circle r="170" fill="%s" opacity=".35" filter="url(#bl)"><animate attributeName="cx" values="150;420;150" dur="16s" repeatCount="indefinite"/><animate attributeName="cy" values="60;300;60" dur="12s" repeatCount="indefinite"/></circle>' % TEAL)
    out.append('<circle r="190" fill="%s" opacity=".30" filter="url(#bl)"><animate attributeName="cx" values="1050;800;1050" dur="15s" repeatCount="indefinite"/><animate attributeName="cy" values="300;60;300" dur="11s" repeatCount="indefinite"/></circle>' % PINK)
    out.append("</g>")

    # row 1: four big numbers
    items = [("REPOSITORIES", d["repos"], TEAL), ("STARS EARNED", d["stars"], VIOLET),
             ("FOLLOWERS", d["followers"], PINK), ("CONTRIBUTIONS / YEAR", d["contribs"], SKY)]
    tw, gap = 285, 20
    for i, (label, val, col) in enumerate(items):
        x = i * (tw + gap)
        out.append(tile(x, 0, tw, 150))
        out.append('<rect x="%d" y="22" width="26" height="4" rx="2" fill="%s"/>' % (x + 26, col))
        out.append('<text x="%d" y="52" class="m" font-size="13" fill="%s" letter-spacing="2">%s</text>' % (x + 26, MUTED, label))
        out.append('<text x="%d" y="128" class="d" font-size="64" fill="%s">%s</text>' % (x + 26, TXT, val))

    # row 2 left: streaks
    y2 = 166
    out.append(tile(0, y2, 590, 186))
    out.append('<text x="30" y="%d" class="m" font-size="13" fill="%s" letter-spacing="2">CODING STREAK</text>' % (y2 + 38, MUTED))
    out.append('<text x="30" y="%d" class="d" font-size="84" fill="url(#g)">%s</text>' % (y2 + 126, d["cur"]))
    out.append('<text x="30" y="%d" class="m" font-size="14" fill="%s">DAYS · CURRENT</text>' % (y2 + 154, MUTED))
    out.append('<line x1="300" y1="%d" x2="300" y2="%d" stroke="#fff" stroke-opacity=".1"/>' % (y2 + 34, y2 + 152))
    out.append('<text x="330" y="%d" class="d" font-size="84" fill="%s">%s</text>' % (y2 + 126, TXT, d["best"]))
    out.append('<text x="330" y="%d" class="m" font-size="14" fill="%s">DAYS · LONGEST</text>' % (y2 + 154, MUTED))
    out.append('<circle cx="546" cy="%d" r="6" fill="%s"><animate attributeName="opacity" values="1;.2;1" dur="2s" repeatCount="indefinite"/></circle>' % (y2 + 38, LIME))

    # row 2 right: languages
    lx = 610
    out.append(tile(lx, y2, 590, 186))
    out.append('<text x="%d" y="%d" class="m" font-size="13" fill="%s" letter-spacing="2">TOP LANGUAGES</text>' % (lx + 30, y2 + 38, MUTED))
    langs = sorted(d["langs"].items(), key=lambda kv: -kv[1][0])[:5]
    total = sum(v[0] for _, v in langs) or 1
    for i, (name, (size, color)) in enumerate(langs):
        yy = y2 + 62 + i * 25
        pct = size * 100.0 / total
        bw = max(6, 300 * pct / 100.0 * 1.0)
        out.append('<text x="%d" y="%d" class="t" font-size="14" fill="%s">%s</text>' % (lx + 30, yy + 12, TXT, name))
        out.append('<rect x="%d" y="%d" width="300" height="9" rx="4.5" fill="#fff" fill-opacity=".07"/>' % (lx + 170, yy + 3))
        out.append('<rect x="%d" y="%d" width="%.1f" height="9" rx="4.5" fill="%s"><animate attributeName="width" from="0" to="%.1f" dur="1.2s" fill="freeze" calcMode="spline" keySplines=".2 .8 .2 1" keyTimes="0;1"/></rect>' % (lx + 170, yy + 3, bw, color, bw))
        out.append('<text x="%d" y="%d" class="mb" font-size="13" fill="%s" text-anchor="end">%.1f%%</text>' % (lx + 560, yy + 12, MUTED, pct))
    out.append("</svg>")
    return "".join(out)


if __name__ == "__main__":
    if "--mock" in sys.argv:
        data = {"repos": 12, "stars": 7, "followers": 9, "contribs": 591, "cur": 12, "best": 14,
                "langs": {"Python": [52000, "#3572A5"], "JavaScript": [41000, "#f1e05a"], "HTML": [9000, "#e34c26"],
                          "CSS": [6000, "#563d7c"], "Jupyter Notebook": [4000, "#DA5B0B"]}}
    else:
        data = fetch()
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(render(data))
    print("wrote", os.path.abspath(OUT))
