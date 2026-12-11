"""Self-contained SVG charts. Every chart has a static, high-contrast baseline."""

from datetime import date, timedelta
from html import escape
from math import log1p

INK = "#f2f7ff"
MUTED = "#bfd0ea"
MINT = "#65ebbd"
BLUE = "#72b4ff"
PALETTE = (BLUE, "#b69aff", MINT, "#ffba80", "#f395c2", "#a0aec4")


def svg(title, description, height, content, width=832):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="t d">\n'
        f'<title id="t">{escape(title)}</title><desc id="d">{escape(description)}</desc>\n'
        f'<rect width="{width}" height="{height}" rx="15" fill="#101b30"/>\n'
        '<g font-family="Segoe UI,Arial,sans-serif">\n'
        + "\n".join(content) + "\n</g>\n</svg>\n"
    )


def label(x, y, value, size=21, color=MUTED, anchor="start", weight=400):
    return (f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
            f'text-anchor="{anchor}" font-weight="{weight}">{escape(str(value))}</text>')


def languages_chart(languages):
    rows = sorted(((k, v) for k, v in languages.items() if v), key=lambda p: (-p[1], p[0]))
    total = sum(v for _, v in rows)
    if len(rows) > 5:
        rows = rows[:5] + [("Remaining languages", sum(v for _, v in rows[5:]))]
    content = [label(26, 38, "Language share by bytes", 25, INK, weight=600)]
    descriptions = []
    if not rows:
        content.append(label(26, 80, "No language data available"))
    left = 26
    cumulative = 0
    for i, (name, value) in enumerate(rows):
        cumulative += value
        right = 26 + round(780 * cumulative / total, 2)
        color = PALETTE[i]
        share = f"{100 * value / total:.1f}%" if value / total >= .0005 else "<0.1%"
        descriptions.append(f"{name} {share}")
        content.append(f'<rect x="{left}" y="58" width="{right-left:.2f}" height="17" fill="{color}"/>')
        left = right
        x, y = 26 + 400 * (i % 2), 115 + 38 * (i // 2)
        short = name if len(name) <= 22 else name[:21] + "…"
        content.extend([f'<circle cx="{x+6}" cy="{y-7}" r="6" fill="{color}"/>',
                        label(x+22, y, short, 20, INK), label(x+378, y, share, anchor="end")])
    return svg("Language distribution", ", ".join(descriptions) or "No data",
               105 + 38 * ((len(rows)+1)//2), content)


def duration(count):
    return f"{count:,} day" + ("" if count == 1 else "s")


def summary_card(authored, merged, external_merged, year, commits, current, longest, *, mobile=False):
    metrics = [
        (f"{authored:,}", "Authored PRs", "All years", "#83c4ff"),
        (f"{merged:,}", "Merged PRs", "All years", "#bf9aff"),
        (f"{external_merged:,}", "External merges", "All years", "#69f2cc"),
        (f"{commits:,}", f"{year} commits", "Public · YTD", "#ffcf8e"),
        (f"{current:,} / {longest:,}", "Streak days", "Current / best", "#8bddff"),
    ]
    content = []
    for i, (value, name, scope, color) in enumerate(metrics):
        x = 90 + 180 * (i % 2 if mobile else i)
        y = 130 * (i // 2) if mobile else 0
        if mobile and i == 4:
            x = 180
        if i and not mobile:
            content.append(f'<path d="M{x - 90} 24v91" stroke="#344563"/>')
        content.extend([label(x, y + 58, value, 42, color, "middle", 700),
                        label(x, y + 90, name, 20, INK, "middle"),
                        label(x, y + 116, scope, 16, MUTED, "middle")])
    description = (f"{authored:,} authored PRs, {merged:,} merged and {external_merged:,} external merges "
                   f"across all available years. {commits:,} public commits in {year} to date. "
                   f"Current streak of {duration(current)} and longest streak of {duration(longest)}.")
    return svg("Profile summary", description, 399 if mobile else 139, content, width=360 if mobile else 900)


def external_card(submitted, merged, active, closed, merged_targets):
    targets = f"{merged_targets:,} external " + ("repository" if merged_targets == 1 else "repositories")
    headline = f"{merged:,} merged " + ("PR" if merged == 1 else "PRs")
    content = [
        '<g transform="translate(36 37)" fill="none" stroke="#bd9bff" stroke-width="4">'
        '<circle cx="5" cy="4" r="5"/><circle cx="5" cy="43" r="5"/><circle cx="39" cy="27" r="5"/>'
        '<path d="M5 9v29M5 11q7 16 29 16"/></g>',
        label(110, 56, headline, 32, "#d2baff", weight=700),
        label(110, 88, f"Across {targets}", 19, MUTED),
    ]
    for x, count, name, color in [(471, submitted, "Submitted", BLUE),
                                  (609, active, "Open", MINT),
                                  (758, closed, "Closed unmerged", "#ffc98a")]:
        content.extend([label(x, 55, f"{count:,}", 33, color, "middle", 700),
                        label(x, 87, name, 18, INK, "middle")])
    description = (f"{headline} across {targets}. {submitted:,} submitted, "
                   f"{active:,} open and {closed:,} closed without merging.")
    return svg("External public pull requests", description, 122, content, width=900)


def streak_chart(current, longest):
    content = ['<path d="M416 22v79" stroke="#344565"/>']
    for x, name, count, color in [(28, "Current streak", current, MINT),
                                  (444, "Longest streak", longest, "#baa5ff")]:
        content.extend([label(x, 40, name, 23),
                        label(x, 89, duration(count), 39, color, weight=700)])
    return svg("Contribution streaks", f"Current {duration(current)}. Longest {duration(longest)}.", 122, content)


def weekly_chart(weeks, start, end):
    peak = max(weeks)
    points = [(27 + i * 15.25, 171 - round(99 * n / max(peak, 1), 2)) for i, n in enumerate(weeks)]
    line = " ".join(f"{x},{y}" for x, y in points)
    content = [label(26, 38, "Weekly contributions", 25, INK, weight=600),
               label(806, 38, f"Peak  {peak:,}", 22, MINT, "end"),
               '<path d="M27 72H805M27 122H805M27 171H805" stroke="#30435e"/>',
               f'<polygon points="27,171 {line} 804.75,171" fill="#528fff" opacity=".22"/>',
               f'<polyline points="{line}" fill="none" stroke="{BLUE}" stroke-width="3" stroke-linejoin="round"/>',
               label(26, 206, start), label(806, 206, end, anchor="end")]
    for (x, y), n in zip(points, weeks):
        content.append(f'<circle cx="{x}" cy="{y}" r="4" fill="{MINT if peak and n == peak else BLUE}"><title>{n}</title></circle>')
    return svg("Weekly contributions", f"{sum(weeks)} contributions over 52 weeks. Peak week totaled {peak}. Final week may be partial.",
               226, content)


def daily_charts(cells, end):
    peak = max(n for _, n in cells)
    snake, blocks, route = [], [], []
    for w in range(52):
        # Alternate direction to keep adjacent columns connected.
        for d in (range(7) if w % 2 == 0 else reversed(range(7))):
            day, n = cells[7*w+d]
            if day > end:
                continue
            level = round(3 * log1p(n) / log1p(peak)) + 1 if n else 0
            color = ("#283952", "#487cc9", BLUE, "#66d9dc", MINT)[level]
            tip = f"<title>{day} · {n}</title>"
            x, y = 27 + 15*w, 25 + 15*d
            snake.append(f'<rect x="{x}" y="{y}" width="12" height="12" rx="3" fill="{color}">{tip}</rect>')
            if n:
                route.append(f"{x+6},{y+6}")
            h = round(46 * log1p(n) / log1p(peak)) if n else 0
            x, y = 31 + 14*w + 9*d, 136 - w + 8*d
            blocks.append((y, x, f'<g transform="translate({x} {y-h})" fill="{color}">{tip}'
                       f'<path opacity=".55" d="M-6 0l8 6v{h+2}l-8 -6Z"/>'
                       f'<path opacity=".76" d="M2 6l5 -1v{h+2}l-5 1Z"/>'
                       '<path d="M-6 0l5 -1 8 6 -5 1Z"/></g>'))
    iso = [block for _, _, block in sorted(blocks)]
    if route:
        snake.append(f'<circle cx="{route[0].split(",")[0]}" cy="{route[0].split(",")[1]}" r="5" fill="#fff"/>')
    if len(route) > 1:
        snake.extend(['<style>.trail{opacity:0}@media (prefers-reduced-motion:no-preference){'
                      '.trail{opacity:1;animation:travel 18s linear 2 forwards}'
                      '@keyframes travel{from{stroke-dashoffset:45}to{stroke-dashoffset:-1000}}}</style>',
                      '<g fill="none" stroke-linecap="round" stroke-linejoin="round">',
                      *[f'<path class="trail" pathLength="1000" d="M{" ".join(route)}" '
                        f'stroke="{color}" stroke-width="{width}" stroke-dasharray="{length} 1100"/>'
                        for color, width, length in [("#ac91ff", 9, 45), ("#fff", 10, "0 44 1")]], '</g>'])
    for content, y in [(snake, 167), (iso, 222)]:
        content.extend([label(26, y, cells[0][0]), label(416, y, f"Daily peak  {peak}", anchor="middle"),
                        label(806, y, end, anchor="end")])
    return (svg("Contribution snake", "The trail visits active dates. Brighter squares mark busier days.", 188, snake),
            svg("Isometric contributions", "Each column is a week. Taller blocks mean more contributions.", 244, iso))


def render(days, languages, current, longest):
    """Anchor rolling charts to activity so idle days do not rewrite every asset."""
    end = date.fromisoformat(max((d for d, n in days.items() if n), default=max(days)))
    start = end - timedelta(days=(end.weekday()+1) % 7 + 51*7)
    dates = [start + timedelta(days=i) for i in range(364)]
    cells = [(day, days.get(day.isoformat(), 0)) for day in dates]
    weeks = [sum(n for _, n in cells[i:i+7]) for i in range(0, 364, 7)]
    snake, calendar = daily_charts(cells, end)
    return {"snake.svg": snake, "calendar.svg": calendar,
            "activity.svg": weekly_chart(weeks, start, end),
            "languages.svg": languages_chart(languages), "streak.svg": streak_chart(current, longest)}
