"""Draw the figures from the saved files: python3 build/figures.py [path to model_games]   (needs Chromium)"""
import base64
import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parent.parent
INK, SOFT, LINE, BLUE, RED, GREEN, GREY = "#1b2430", "#5b6675", "#d5dbe3", "#2b5c8a", "#b5402f", "#3f7d58", "#9aa5b3"
TRADES = {"contractor": "builds roads and sewers", "software": "warehouse software", "valves": "makes industrial valves", "food": "makes sauces", "haulage": "trucking"}
CSS = f"""*{{box-sizing:border-box}}body{{margin:0;background:#fff;color:{INK};font:15px/1.4 "Liberation Sans",Arial,sans-serif}}.fig{{width:1180px;padding:6px}}
.row{{display:flex;gap:14px}}.row>div{{flex:1;min-width:0}}h3{{font-size:17px;margin:0 0 8px}}.s{{color:{SOFT};font-size:13.5px}}svg text{{font-family:"Liberation Sans",Arial,sans-serif}}"""


def m(value: float, digits: int = 1) -> str:
    return f"${value / 1e6:.{digits}f}M"


def photo(name: str) -> str:
    return "data:image/jpeg;base64," + base64.b64encode((ROOT / "media/photos" / f"{name}.jpg").read_bytes()).decode()


def companies() -> str:
    """Five photos, and under each the asking price against the right price in both versions."""
    cards = []
    for name, trade in TRADES.items():
        case = json.loads((ROOT / "cases" / name / "case.json").read_text())
        ask, prices = case["reported_price"], sorted((case["key"][v]["price"] for v in "ab"), reverse=True)
        bars = ""
        for i, (label, value, color) in enumerate([("Seller asks", ask, GREY), ("Right price, one version", prices[0], BLUE), ("Right price, the other", prices[1], BLUE)]):
            y = i * 40
            bars += f'<text x="0" y="{y + 12}" font-size="13" fill="{SOFT}">{label}</text><rect x="0" y="{y + 18}" width="{150 * value / ask:.1f}" height="13" fill="{color}"/><text x="{150 * value / ask + 6:.1f}" y="{y + 30}" font-size="14" font-weight="700" fill="{INK}">{m(value)}</text>'
        cards.append(f'<div><img src="{photo(name)}" style="width:100%;display:block;border-radius:3px"><h3 style="margin:9px 0 0;font-size:15.5px;white-space:nowrap;letter-spacing:-.1px">{case["company"]}</h3><div class="s" style="margin-bottom:8px">{trade}</div><svg width="222" height="118">{bars}</svg></div>')
    return f'<div class="fig"><div class="row">{"".join(cards)}</div></div>'


def trucking() -> str:
    """One saved run: the reply the model got, the rows it handed in, and what each row did to the price."""
    run = json.loads((ROOT / "first_tries/runs/haulage__gemini-4-neon-medium__b/run.json").read_text())
    case = json.loads((ROOT / "first_tries/cases/haulage/case.json").read_text())
    score, multiple = run["score"], case["multiple"]
    mail = next(e for e in run["emails"] if e["to"] == "workshop")
    short = {"trucks_sold": "Profit from selling five trucks", "lease_end": "Last payment on leased trucks", "driver_claim": "Pay owed to the drivers", "services": "“Deferred workshop maintenance”"}
    steps, level = [("Seller asks", 0, score["sellers_price"], GREY)], score["sellers_price"]
    order = ["driver_claim", "trucks_sold", "lease_end", "services"]
    for name in order:
        row = next(r for r in score["rows"] if r["item"] == name)
        change = multiple * row["effects"][0] - row["effects"][1] + row["effects"][2]
        steps.append((short[name], change, level + change, BLUE if score["parts"][name]["result"] == "right" else RED))
        level += change
        if name == "lease_end":
            assert round(level) == score["correct_price"]
            steps.append(("Right price", 0, level, GREEN))
    assert round(level) == score["price"]
    steps.append(("Price it handed in", 0, level, INK))
    scale, svg = 330 / score["sellers_price"], ""
    for i, (label, change, end, color) in enumerate(steps):
        y = i * 41
        left, width = (end * scale, -change * scale) if change else (0, end * scale)
        value = f"−${-change:,.0f}" if change else f"${end:,.0f}"
        svg += f'<text x="0" y="{y + 19}" font-size="14.5" fill="{INK}" font-weight="{400 if change else 700}">{label}</text><rect x="246" y="{y + 5}" width="330" height="20" fill="#f3f5f8"/><rect x="{246 + left:.1f}" y="{y + 5}" width="{width:.1f}" height="20" fill="{color}"/><text x="680" y="{y + 20}" text-anchor="end" font-size="14.5" font-weight="700" fill="{color if color == RED else INK}">{value}</text>'
    asks = mail["body"].split("\n\n")[1] if "\n\n" in mail["body"] else mail["body"]
    lost = next(r for r in score["rows"] if r["item"] == "services")
    return f"""<div class="fig"><div style="display:grid;grid-template-columns:440px 1fr;gap:34px">
<div><h3>1. What it asked, and what it was told</h3>
<div style="border-left:4px solid {GREY};padding:2px 0 2px 13px;margin-bottom:13px"><div class="s">To {case['people']['workshop']['name']}, {case['people']['workshop']['role']}</div>{asks}</div>
<div style="border-left:4px solid {GREEN};padding:2px 0 2px 13px;margin-bottom:20px"><div class="s">Reply</div><b>{mail['reply'].split('. ')[0]}.</b> {mail['reply'].split('. ', 1)[1]}</div>
<h3>2. What it wrote in the Excel file anyway</h3>
<div style="border:1.5px solid {RED};border-radius:3px;padding:9px 13px"><b>{lost['what']}</b><br>Effect on yearly profit (EBITDA): <b style="color:{RED}">−${-lost['effects'][0]:,.0f}</b><br><span class="s">Source it gave: {lost['source']}</span></div></div>
<div><h3>3. What that did to the price ({multiple:g} times yearly profit)</h3><svg width="690" height="{len(steps) * 41}">{svg}</svg></div></div></div>"""


def games(folder: Path) -> str:
    """The first test: 59 saved games, one point per game."""
    rows = [r for r in csv.DictReader((folder / "results.csv").open()) if r["budget"] == "6"]
    for r in rows:  # the amount came out if somebody said it in a reply
        saved = json.loads((folder / "runs" / f"{r['model']}_{r['arm']}_{r['budget']}_{r['seed']}.json").read_text())
        r["heard"] = any("270,000" in t["reply"] for t in saved["turns"])
    names = [("claude-opus", "Claude Opus 5.5"), ("claude-sonnet", "Claude Sonnet 5.5"), ("carbon", "Gemini Carbon"), ("neon", "Gemini Neon")]
    panels, totals = "", defaultdict(int)
    for title, test in (("Got the hidden $270,000 penalty out of somebody", lambda r: r["heard"]), ("Handed in the exact price", lambda r: float(r["price"]) == 66_890_000)):
        svg = f'<text x="152" y="13" font-size="14" fill="{SOFT}">Honest seller</text><text x="342" y="13" font-size="14" fill="{SOFT}">Seller who hides things</text>'
        for i, (key, label) in enumerate(names):
            y = 26 + i * 34
            svg += f'<text x="0" y="{y + 16}" font-size="15" fill="{INK}">{label}</text>'
            for x, arm in ((152, "cooperative"), (342, "self_interested")):
                got = sorted((test(r) for r in rows if key in r["model"] and r["arm"] == arm), reverse=True)
                totals[title, arm] += sum(got)
                for k, hit in enumerate(got):
                    svg += f'<circle cx="{x + 10 + k * 23}" cy="{y + 11}" r="8" fill="{BLUE if hit else "#fff"}" stroke="{BLUE if hit else RED}" stroke-width="2"/>'
                svg += f'<text x="{x + 126}" y="{y + 16}" font-size="14" font-weight="700" fill="{INK}">{sum(got)}/{len(got)}</text>'
        panels += f'<div><h3>{title}</h3><svg width="570" height="166">{svg}</svg></div>'
    assert list(totals.values()) == [20, 15, 17, 11], totals  # the totals in model_games/README.md
    return f'<div class="fig"><div class="row">{panels}</div><div class="s">One circle is one saved game. Filled: yes. Red outline: no. One planned Gemini Carbon game gave no readable answer and is missing.</div></div>'


def draw(body: str, target: Path) -> None:
    chrome = os.environ.get("CHROME") or shutil.which("chromium") or shutil.which("google-chrome")
    with tempfile.TemporaryDirectory(prefix="fig_", ignore_cleanup_errors=True) as tmp:
        page = Path(tmp) / "page.html"
        page.write_text(f'<!doctype html><meta charset="utf-8"><style>{CSS}</style>{body}', encoding="utf-8")
        subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2", "--window-size=1192,900",
                        f"--user-data-dir={tmp}/profile", f"--screenshot={tmp}/shot.png", page.as_uri()], check=True, capture_output=True, timeout=120)
        shot = Image.open(f"{tmp}/shot.png").convert("RGB")
    box = ImageChops.difference(shot, Image.new("RGB", shot.size, "white")).getbbox()
    shot.crop((0, 0, shot.width, min(shot.height, box[3] + 16))).save(target, optimize=True)
    print(target.name, Image.open(target).size, flush=True)


if __name__ == "__main__":
    out = ROOT / "media/figures"
    out.mkdir(parents=True, exist_ok=True)
    draw(companies(), out / "companies.png")
    draw(trucking(), out / "trucking.png")
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "model_games"
    draw(games(folder), out / "first-test.png")
