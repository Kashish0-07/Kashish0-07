"""Builds assets/contributions.svg and assets/numbers.svg from live GitHub data."""
import os, json, datetime, urllib.request

USER = os.environ.get("GH_USER", "Kashish0-07")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
MOCK = os.environ.get("MOCK") == "1"

CARD, RED, DRED, CREAM, MUTED, EDGE, GRID = "#070605", "#b30f1f", "#6b0a14", "#e8e1d5", "#8a7a66", "#14110f", "#16120f"
SERIF = "Georgia, 'Times New Roman', serif"
MONO = "'Courier New', Consolas, monospace"

QUERY = """
query($login:String!){
  user(login:$login){
    followers{totalCount}
    repositories(ownerAffiliations:OWNER, privacy:PUBLIC, first:100){
      totalCount
      nodes{stargazerCount}
    }
    contributionsCollection{
      contributionCalendar{
        totalContributions
        weeks{contributionDays{date contributionCount}}
      }
    }
  }
}"""

def fetch():
    if MOCK:
        import random; random.seed(3)
        start = datetime.date.today() - datetime.timedelta(days=364)
        days = [{"date": (start + datetime.timedelta(d)).isoformat(),
                 "contributionCount": random.choice([0,0,0,0,1,2,3,8]) if d > 150 else 0} for d in range(365)]
        return {"followers": 4, "repos": 3, "stars": 2, "total": sum(d["contributionCount"] for d in days), "days": days}
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json", "User-Agent": "profile-stats"},
    )
    u = json.load(urllib.request.urlopen(req))["data"]["user"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    return {"followers": u["followers"]["totalCount"], "repos": u["repositories"]["totalCount"],
            "stars": sum(n["stargazerCount"] for n in u["repositories"]["nodes"]),
            "total": cal["totalContributions"], "days": days}

def streak(days):
    counts = [d["contributionCount"] for d in days]
    i = len(counts) - 1
    if counts and counts[i] == 0:  # today may not have activity yet
        i -= 1
    n = 0
    while i >= 0 and counts[i] > 0:
        n += 1; i -= 1
    return n

def wrap(w, h, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">\n<rect width="{w}" height="{h}" fill="#0d1117"/>\n{body}\n</svg>\n'

def contributions(data, stamp):
    w, h = 900, 300
    x0, x1, y0, y1 = 40, 860, 92, 232
    days = data["days"]
    counts = [d["contributionCount"] for d in days]
    top = max(max(counts), 4)
    step = (x1 - x0) / max(len(counts) - 1, 1)
    pts = [(x0 + i * step, y1 - (c / top) * (y1 - y0)) for i, c in enumerate(counts)]
    b = f'<rect x="10" y="10" width="880" height="280" fill="{CARD}" stroke="{EDGE}"/>'
    b += f'<rect x="10" y="286" width="880" height="4" fill="{RED}"/>'
    b += f'<text x="40" y="48" font-family="{MONO}" font-size="12" letter-spacing="4" fill="{RED}">CONTRIBUTION ACTIVITY</text>'
    b += f'<text x="860" y="48" text-anchor="end" font-family="{MONO}" font-size="12" letter-spacing="3" fill="{MUTED}">{data["total"]:,} IN THE LAST YEAR</text>'
    b += f'<text x="860" y="68" text-anchor="end" font-family="{MONO}" font-size="10" letter-spacing="3" fill="#5c5040">UPDATED {stamp}</text>'
    for k in range(5):
        y = y0 + k * (y1 - y0) / 4
        b += f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="{GRID}"/>'
    b += f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="none" stroke="{RED}" stroke-width="1.6" stroke-linejoin="round"/>'
    last_m, last_x = None, -999
    for i, d in enumerate(days):
        dt = datetime.date.fromisoformat(d["date"])
        if dt.month != last_m:
            x = x0 + i * step
            if x - last_x >= 45:
                b += f'<text x="{x:.1f}" y="256" font-family="{MONO}" font-size="10" letter-spacing="2" fill="#6b5d48">{dt.strftime("%b").upper()}</text>'
                last_x = x
            last_m = dt.month
    return wrap(w, h, b)

def numbers(data, stamp):
    w, h = 900, 190
    cols = [("CONTRIBUTIONS", f'{data["total"]:,}'), ("DAY STREAK", str(streak(data["days"]))),
            ("REPOSITORIES", str(data["repos"])), ("STARS", str(data["stars"])), ("FOLLOWERS", str(data["followers"]))]
    cw = 860 / 5
    b = f'<rect x="10" y="10" width="880" height="170" fill="{CARD}" stroke="{EDGE}"/><rect x="10" y="176" width="880" height="4" fill="{RED}"/>'
    for i, (lab, val) in enumerate(cols):
        cx = 20 + cw * i + cw / 2
        if i:
            b += f'<line x1="{20 + cw*i:.1f}" y1="38" x2="{20 + cw*i:.1f}" y2="136" stroke="#1c1815"/>'
        b += f'<text x="{cx:.1f}" y="62" text-anchor="middle" font-family="{MONO}" font-size="11" letter-spacing="3" fill="{RED}">{lab}</text>'
        b += f'<text x="{cx:.1f}" y="122" text-anchor="middle" font-family="{SERIF}" font-size="54" fill="{CREAM}">{val}</text>'
    b += f'<text x="30" y="164" font-family="{MONO}" font-size="10" letter-spacing="3" fill="#5c5040">UPDATED {stamp}</text>'
    return wrap(w, h, b)

if __name__ == "__main__":
    data = fetch()
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%d %b %Y").upper()
    os.makedirs("assets", exist_ok=True)
    open("assets/contributions.svg", "w").write(contributions(data, stamp))
    open("assets/numbers.svg", "w").write(numbers(data, stamp))
    print("done", data["total"], streak(data["days"]), data["repos"], data["stars"], data["followers"])
