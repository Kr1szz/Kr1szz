"""Draw the last year of GitHub contributions as a drum score (score.svg)."""
import datetime as dt
import json
import os
import sys
import urllib.request

USER = "Kr1szz"
QUERY = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date contributionCount contributionLevel}}}}}}"""
# colour and radius per level: rest, p, mf, f, ff (colours from the header still)
LEVELS = {
    "NONE": ("#3a2a1b", 1.5),
    "FIRST_QUARTILE": ("#7d4a26", 3.2),
    "SECOND_QUARTILE": ("#b9702c", 4.2),
    "THIRD_QUARTILE": ("#e49e40", 5.1),
    "FOURTH_QUARTILE": ("#fefbba", 6.0),
}
STEP, LEFT, TOP, LOOP = 14.4, 48, 74, 16  # px, px, px, seconds
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"


def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"u": USER}}).encode(),
        {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "score"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.load(res)


def verdict(days):
    """Compare the last 28 days with the whole year."""
    counts = [d["contributionCount"] for d in days]
    year, now = sum(counts) / len(counts), sum(counts[-28:]) / 28
    if now > year * 1.25:
        return "rushing."
    if now < year * 0.75:
        return "dragging."
    return "that's my tempo."


def draw(data):
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    right = LEFT + (len(weeks) - 1) * STEP
    bottom = TOP + 6 * STEP
    width, height = right + LEFT, bottom + 62
    o = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:.0f} {height:.0f}" role="img" font-family="{FONT}" font-size="12">',
        f'<title>{cal["totalContributions"]} contributions in the last year, drawn as a drum score</title>',
        f"""<style>
.w{{opacity:.8;animation:hit {LOOP}s linear infinite}}
.p{{animation:sweep {LOOP}s linear infinite}}
@keyframes hit{{0%{{opacity:1;filter:brightness(1.7)}}9%{{opacity:.8;filter:none}}100%{{opacity:.8}}}}
@keyframes sweep{{to{{transform:translateX({right - LEFT:.1f}px)}}}}
@media(prefers-reduced-motion:reduce){{.w{{animation:none;opacity:1}}.p{{display:none}}}}
</style>""",
        '<rect width="100%" height="100%" rx="6" fill="#14100b"/>',
        f'<text x="{LEFT - 6}" y="30" fill="#e49e40">were you rushing or were you dragging?</text>',
        f'<text x="{right + 6:.1f}" y="30" fill="#fefbba" text-anchor="end">{verdict(days)}</text>',
    ]
    for r in range(7):  # one line per weekday
        y = TOP + r * STEP
        o.append(f'<path d="M{LEFT - 10} {y:.1f}H{right + 10:.1f}" stroke="#2a1f14"/>')
    for r, name in ((1, "mon"), (3, "wed"), (5, "fri")):
        o.append(f'<text x="{LEFT - 16}" y="{TOP + r * STEP + 3.5:.1f}" fill="#8a6540" font-size="10" text-anchor="end">{name}</text>')
    month = None
    for i, w in enumerate(weeks):  # a bar line where each month starts
        first = dt.date.fromisoformat(w["contributionDays"][0]["date"])
        if month is not None and first.month != month:
            x = LEFT + (i - 0.5) * STEP
            o.append(f'<path d="M{x:.1f} {TOP}V{bottom:.1f}" stroke="#51341f"/>')
            if i < len(weeks) - 2:
                o.append(f'<text x="{x + 2:.1f}" y="{TOP - 13}" fill="#8a6540" font-size="10">{first:%b}</text>'.lower())
        month = first.month
    o.append(f'<path d="M{LEFT - 10} {TOP}V{bottom:.1f}M{right + 10:.1f} {TOP}V{bottom:.1f}" stroke="#73462b"/>')
    o.append(f'<path d="M{right + 14:.1f} {TOP}V{bottom:.1f}" stroke="#73462b" stroke-width="3"/>')
    for i, w in enumerate(weeks):
        delay = i / (len(weeks) - 1) * LOOP - LOOP
        o.append(f'<g class="w" style="animation-delay:{delay:.2f}s">')
        for d in w["contributionDays"]:
            row = (dt.date.fromisoformat(d["date"]).weekday() + 1) % 7  # sunday first
            fill, radius = LEVELS[d["contributionLevel"]]
            o.append(f'<circle cx="{LEFT + i * STEP:.1f}" cy="{TOP + row * STEP:.1f}" r="{radius}" fill="{fill}"/>')
        o.append("</g>")
    o.append(f'<path class="p" d="M{LEFT} {TOP - 8}V{bottom + 8:.1f}" stroke="#fefbba" stroke-opacity=".55"/>')
    y = bottom + 38
    o.append(f'<text x="{LEFT - 6}" y="{y:.1f}" fill="#8a6540">{cal["totalContributions"]} notes, last 12 months</text>')
    x = right - 162
    for name, (fill, radius) in zip(("rest", "p", "mf", "f", "ff"), LEVELS.values()):
        o.append(f'<circle cx="{x:.1f}" cy="{y - 4:.1f}" r="{radius}" fill="{fill}"/>')
        o.append(f'<text x="{x + 9:.1f}" y="{y:.1f}" fill="#8a6540" font-size="10" font-style="italic">{name}</text>')
        x += 46 if name == "rest" else 36
    o.append("</svg>")
    return "\n".join(o) + "\n"


if __name__ == "__main__":
    # optional argument: a saved API response, to draw without a token
    source = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else fetch()
    svg = draw(source)
    with open("score.svg", "w") as f:
        f.write(svg)
