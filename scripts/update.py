"""Refresh only marked README regions and the five generated charts."""
import argparse
from datetime import datetime, timezone
from html import escape
from pathlib import Path
import re
from xml.etree import ElementTree

from . import art, github

ROOT = Path(__file__).resolve().parents[1]


def streaks(days):
    run = longest = 0
    values = [days[d] for d in sorted(days)]
    for count in values:
        run = run + 1 if count else 0
        longest = max(longest, run)
    current = 0
    for count in reversed(values if values and values[-1] else values[:-1]):
        if not count:
            break
        current += 1
    return current, longest


def totals(prs):
    merged = sum(bool(p["merged"]) for p in prs)
    active = sum(p["state"] == "open" for p in prs)
    if any(p["merged"] and p["state"] != "closed" for p in prs):
        raise ValueError("Conflicting pull request state")
    rate = f"{merged / len(prs):.1%}" if prs else "—"
    return len(prs), merged, active, len(prs) - merged - active, rate


def title(raw):
    clean = escape(" ".join(raw.split()), quote=False)
    return re.sub(r"([\\`*_{}\[\]()|~])", r"\\\1", clean)


def listing(prs, merged):
    key = "merged" if merged else "updated_at"
    rows = [p for p in prs if (p["merged"] if merged else p["state"] == "open")]
    lines = []
    for p in sorted(rows, key=lambda p: (p[key], p["html_url"]), reverse=True)[:4]:
        state = "Merged " + p[key][:10] if merged else ("Draft" if p.get("draft") else "Open")
        lines.append(f"- [{p['repo']}#{p['number']}]({p['html_url']}) · {state}<br>\n  {title(p['title'])}")
    return "\n".join(lines) or "None currently listed."


def sections(data, current, longest, language_alt):
    ext = data["external"]
    n, merged, active, closed, rate = totals(ext)
    orgs = ", ".join(data["orgs"]) or "none"
    external = f"""### External pull requests · all available years

**{n} authored** · {merged} merged · {active} open · {closed} closed without merging · **{rate} merged**

These PRs span **{data['targets']} repositories** owned by other developers or by **{len(data['orgs'])} organizations** ({orgs}).

### Recently merged

{listing(ext, True)}

### Open work

{listing(ext, False)}

[All external pull requests](https://github.com/search?q=is%3Apr+is%3Apublic+author%3A{github.USER}+-user%3A{github.USER}&type=pullrequests) · [All authored pull requests](https://github.com/search?q=is%3Apr+author%3A{github.USER}+is%3Apublic&type=pullrequests)"""
    n, merged, active, closed, rate = totals(data["prs"])
    days, year = data["days"], data["year"]
    ytd = sum(v for d, v in days.items() if d.startswith(str(year)))
    latest = max((d for d, v in days.items() if v), default="none")
    activity = f"""**{year} to date** · {ytd:,} calendar contributions · {data['commits']:,} public commits by author date on indexed default branches

| Public profile | All available years |
| --- | ---: |
| Calendar contributions since joining | {sum(days.values()):,} |
| Pull requests authored, including my repositories | {n} |
| Merged | {merged} |
| Open | {active} |
| Closed without merging | {closed} |
| Merged as a share of all authored | {rate} |
| Issues opened | {data['issues']} |
| Reviews submitted | {data['submitted']} |
| Distinct pull requests reviewed | {data['reviews']} |

I currently own **{data['repos']} public repositories** with **{data['stars']} stars** in total. Language shares use code bytes across my public non-forks.

![Language share by bytes · {language_alt}](assets/languages.svg)

The charts cover 52 weeks ending with my latest active day ({latest}). Streaks use the full calendar since I joined.

![Weekly GitHub contributions](assets/activity.svg)

![Current streak of {current} days and longest streak of {longest} days](assets/streak.svg)"""
    return {"external": external, "activity": activity}


def replace(text, blocks):
    for name, content in blocks.items():
        start, end = (f"<!-- {name}:{tag} -->" for tag in ("start", "end"))
        if text.count(start) != 1 or text.count(end) != 1 or text.index(start) >= text.index(end):
            raise ValueError(f"Missing, duplicate or reversed {name} markers")
        text = text[:text.index(start)+len(start)] + "\n\n" + content + "\n\n" + text[text.index(end):]
    return text


def write(data, root=ROOT):
    current, longest = streaks(data["days"])
    readme = root / "README.md"
    charts = art.render(data["days"], data["languages"], current, longest)
    description = ElementTree.fromstring(charts["languages.svg"]).findtext("{http://www.w3.org/2000/svg}desc")
    updated = replace(readme.read_text(), sections(data, current, longest, title(description)))
    files = {readme: updated}
    for name, svg in charts.items():
        ElementTree.fromstring(svg)
        files[root / "assets" / name] = svg
    for path, content in files.items():
        if not path.exists() or path.read_bytes() != content.encode():
            path.write_bytes(content.encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public-calendar", action="store_true", help="Use public GitHub HTML without GraphQL")
    args = parser.parse_args()
    write(github.collect(datetime.now(timezone.utc).date(), args.public_calendar))
