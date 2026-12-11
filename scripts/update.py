"""Refresh marked README regions and their local graphics."""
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


def chart_description(svg):
    description = ElementTree.fromstring(svg).findtext("{http://www.w3.org/2000/svg}desc")
    return title(description)


def sections(data, charts, all_totals, external_totals):
    ext = data["external"]
    n, merged, active, closed, rate = external_totals
    orgs = ", ".join(data["orgs"]) or "none"
    description = escape(ElementTree.fromstring(charts["stats.svg"]).findtext("{http://www.w3.org/2000/svg}desc"))
    summary = f"""<picture>
  <source media="(max-width: 600px)" srcset="assets/stats-mobile.svg">
  <img src="assets/stats.svg" alt="{description}">
</picture>"""
    external = f"""![{chart_description(charts['external.svg'])}](assets/external.svg)

### Recently merged

{listing(ext, True)}

### Open pull requests

{listing(ext, False)}

<details>
<summary>All-time external PR totals</summary>

Across all outcomes, I’ve submitted {n} public PRs to {data['targets']} external repositories, including those owned by {len(data['orgs'])} organizations ({orgs}).

| External PRs | All available years |
| --- | ---: |
| Merged | {merged} |
| Open | {active} |
| Closed without merging | {closed} |
| Merged as a share of all submitted | {rate} |

</details>

[All external pull requests](https://github.com/search?q=is%3Apr+is%3Apublic+author%3A{github.USER}+-user%3A{github.USER}&type=pullrequests) · [All authored pull requests](https://github.com/search?q=is%3Apr+author%3A{github.USER}+is%3Apublic&type=pullrequests)"""
    n, merged, active, closed, rate = all_totals
    days, year = data["days"], data["year"]
    ytd = sum(v for d, v in days.items() if d.startswith(str(year)))
    latest = max((d for d, v in days.items() if v), default="none")
    language_alt = chart_description(charts["languages.svg"])
    activity_alt = chart_description(charts["activity.svg"])
    streak_text = chart_description(charts["streak.svg"])
    activity = f"""**{year} to date** · {ytd:,} calendar contributions · {data['commits']:,} public commits by author date on indexed default branches

<details>
<summary>All-time contributions, pull requests, issues and reviews</summary>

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

</details>

I currently own **{data['repos']} public repositories** with **{data['stars']} stars** in total.

The charts cover 52 weeks ending with my latest active day ({latest}). Streaks use the full calendar since I joined.

![{activity_alt}](assets/activity.svg)

![Isometric daily contribution calendar. Taller blocks indicate busier days.](assets/calendar.svg)

[![Animated snake following active contribution days](assets/snake.svg)](assets/snake.svg)

### Language distribution

Language shares use code bytes across my public non-fork repositories.

![Language share by bytes · {language_alt}](assets/languages.svg)

<details>
<summary>Read the charts as text</summary>

- **Weekly activity** · {activity_alt}
- **Streaks** · {streak_text}
- **Language share by bytes** · {language_alt}

</details>"""
    return {"summary": summary, "external": external, "activity": activity}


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
    all_totals = totals(data["prs"])
    external_totals = totals(data["external"])
    merged_targets = len({p["repo"] for p in data["external"] if p["merged"]})
    summary_values = (all_totals[0], all_totals[1], external_totals[1],
                      data["year"], data["commits"], current, longest)
    charts["stats.svg"] = art.summary_card(*summary_values)
    charts["stats-mobile.svg"] = art.summary_card(*summary_values, mobile=True)
    charts["external.svg"] = art.external_card(*external_totals[:4], merged_targets)
    blocks = sections(data, charts, all_totals, external_totals)
    updated = replace(readme.read_text(), blocks)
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
