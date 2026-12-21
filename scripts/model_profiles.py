"""Model histories from the same production rows as the interactive explorer."""
import csv
from datetime import date
from html import escape
from math import isfinite
from pathlib import Path
from string import Template
from urllib.parse import urlencode

from refresh import bounds

# Editorial comparisons use fixed quarters. Their source is the linked Backblaze
# production table, including the average age (months) column of Q2 2026 only.
SEAGATE, TEY, TE, WDC = 'ST16000NM001G', 'MG08ACA16TEY', 'MG08ACA16TE', 'WUH721816ALE6L4'
MODELS = {
    SEAGATE: ('Seagate', 43.7, '2026-Q2', 'Why can fewer failures mean a higher rate?'),
    TEY: ('Toshiba', 53.5, '2025-Q3', 'What happened in Q3 2025?'),
    TE: ('Toshiba', 51.4, '2025-Q3', 'Why the final Y matters'),
    WDC: ('WDC', 37.5, '2026-Q2', 'Did the fleet grow as fast as failures?'),
}
WINDOW = ('2025-Q1', '2025-Q2', '2025-Q3', '2025-Q4', '2026-Q1', '2026-Q2')
TEMPLATE = Template(Path(__file__).with_name('model_profile.html').read_text(encoding='utf-8'))


def label(period):
    year, quarter = period.split('-')
    return f'{quarter} {year}'


def explorer(model, period):
    return '../../?' + escape(urlencode({'model': model, 'quarter': period})) + '#fleet'


def pooled(rows):
    failures = sum(r['failures'] for r in rows)
    days = sum(r['days'] for r in rows)
    return failures, days, failures * 36500 / days


def production(quarters):
    groups = {}
    periods = {}
    for q in quarters:
        period = q['id']
        if (period in periods or [q['start'], q['end']] != bounds(period)
                or not q['source'].startswith('https://www.backblaze.com/blog/')):
            raise ValueError(f'Review quarter {period}')
        periods[period] = q
        for row in q['rows']:
            model = row['model']
            rows = groups.setdefault(model, {})
            if model in MODELS and (row['maker'] != MODELS[model][0] or row['tb'] != 16):
                raise ValueError(f'Review identity of {model}')
            if (period in rows or row['days'] <= 0 or row['drives'] <= 0
                    or not 0 <= row['failures'] <= row['days'] or not isfinite(row['afr'])
                    or abs(row['afr'] - row['failures'] * 36500 / row['days']) > .0051):
                raise ValueError(f'Review production totals for {period} {model}')
            rows[period] = row
    if list(periods) != sorted(periods) or any(
        not set(WINDOW) <= groups.get(model, {}).keys() for model in MODELS
    ):
        raise ValueError('Review historical drive coverage before publishing')
    if '2026-Q2' not in groups.get('ST16000NM002J', {}):
        raise ValueError('Review the Q2 2026 Seagate comparison model')
    return periods, groups


def reading(model, groups, periods):
    rows = groups[model]
    if model == SEAGATE:
        peer = 'ST16000NM002J'
        a, b = rows['2026-Q2'], groups[peer]['2026-Q2']
        return (f'In Q2 2026 Backblaze recorded {a["failures"]} failures for {model} over {a["days"]:,} drive-days. '
                f'Another 16 TB Seagate model, <a href="{explorer(peer, "2026-Q2")}">{peer}</a>, recorded '
                f'{b["failures"]} over just {b["days"]:,}. That smaller sample yielded {b["afr"]:.2f}% annualized '
                f'compared with {a["afr"]:.2f}% here.</p><p>At the same exposure, one more failure would add '
                f'{36500 / b["days"]:.2f} percentage points to the smaller group’s rate and only '
                f'{36500 / a["days"]:.2f} points to this one. Check drive-days alongside any rate.')
    if model == TEY:
        event = rows['2025-Q3']
        total, days, _ = pooled([rows[p] for p in WINDOW])
        rate = pooled([rows[p] for p in WINDOW if p != '2025-Q3'])[2]
        followup = escape(periods['2025-Q4']['article'])
        return (f'Q3 2025 accounted for {event["failures"]} of {total} failures from Q1 2025 through Q2 2026 '
                f'on just {event["days"]/days:.1%} of the drive-days. That quarter’s {event["afr"]:.2f}% was '
                f'annualized. The other five quarters together came to {rate:.2f}%.</p>'
                f'<p><a href="{followup}">Backblaze’s follow-up</a> describes firmware work with Toshiba. '
                f'Q4 fell to {rows["2025-Q4"]["afr"]:.2f}%. The counts alone cannot isolate a cause. '
                'The pooled rate above includes the spike.')
    if model == TE:
        a, b = rows['2025-Q3'], groups[TEY]['2025-Q3']
        first = pooled([rows[p] for p in WINDOW[:2]])[2]
        second = pooled([rows[p] for p in WINDOW[-2:]])[2]
        return (f'The Q3 2025 spike belonged to <a href="../{TEY.lower()}/">{TEY}</a> with '
                f'{b["failures"]} failures and a {b["afr"]:.2f}% annualized rate. The model ending in TE had '
                f'{a["failures"]} failures and a rate of {a["afr"]:.2f}% over {a["days"]:,} drive-days.</p>'
                f'<p>For TE alone, the first half of 2025 came to {first:.2f}% annualized. '
                f'The same months in 2026 came to {second:.2f}%. Match the entire model string before applying either comparison.')
    old = pooled([rows[p] for p in WINDOW[:2]])
    new = pooled([rows[p] for p in WINDOW[-2:]])
    return (f'Backblaze logged {old[0]} failures in the first half of 2025 and {new[0]} in the first half of 2026. '
            f'Drive-days rose by only {new[1]/old[1]-1:.1%}, from {old[1]:,} to {new[1]:,}. '
            f'The corresponding annualized rates were {old[2]:.2f}% and {new[2]:.2f}%.</p>'
            f'<p>The increase appears in both quarters when compared with the same quarter a year earlier. '
            'The mix of individual disks can change even when the fleet size barely moves.')


def compare(groups, model):
    lines = []
    for other, (maker, age, *_) in MODELS.items():
        count, days, rate = pooled([groups[other][p] for p in WINDOW])
        if model == other:
            name = f'{other} <small>(here)</small>'
        else:
            name = f'<a href="../{other.lower()}/">{other}</a>'
        lines.append(f'<tr><th scope="row">{name}</th><td>{rate:.2f}%</td><td>{count:,}</td>'
                     f'<td>{days:,}</td><td>{maker}</td><td>{age:.1f}</td></tr>')
    return ''.join(lines)


def render(target, dataset, base):
    periods, groups = production(dataset['quarters'])
    retrieved = date.fromisoformat(dataset['status']['retrieved'])
    urls, links = [], []
    for model, (maker, _, focus, heading) in MODELS.items():
        folder = target / model.lower()
        folder.mkdir()
        rows = groups[model]
        failures, days, rate = pooled(list(rows.values()))
        first, latest = next(iter(rows)), next(reversed(rows))
        period = f'{label(first)} – {label(latest)}'
        title = f'{maker} {model} failure rate · 16 TB Backblaze data'
        desc = (f'Backblaze recorded {failures:,} failures over {days:,} drive-days for {model} '
                f'({period}). See the {rate:.2f}% annualized rate and quarterly comparisons.')
        url = f'{base}models/{model.lower()}/'
        chart, table = [], []
        peak = max(r['afr'] for r in rows.values()) or 1
        with (folder / 'quarters.csv').open('w', encoding='utf-8', newline='') as file:
            writer = csv.writer(file)
            writer.writerow(['model', 'quarter', 'quarter_end_drives', 'drive_days', 'failures',
                             'annualized_failure_rate_percent', 'backblaze_table'])
            for key, q in periods.items():
                row = rows.get(key)
                if row is None:
                    chart.append(f'<div>{label(key)} · No published row</div>')
                    continue
                link = explorer(model, key)
                afr = row['afr']
                css = 'focus' if key == focus else ''
                chart.append(f'<a class="{css}" href="{link}">{label(key)}<span aria-hidden="true">'
                             f'<i style="width:{100 * afr / peak:.4f}%"></i></span><b>{afr:.2f}%</b></a>')
                table.append(f'<tr><th scope="row"><a href="{link}">{label(key)}</a></th><td>{afr:.2f}%</td>'
                             f'<td>{row["failures"]:,}</td><td>{row["days"]:,}</td><td>{row["drives"]:,}</td>'
                             f'<td><a href="{escape(q["source"])}" aria-label="Backblaze table for {label(key)}">Source</a></td></tr>')
                writer.writerow([model, key, row['drives'], row['days'], row['failures'], afr, q['source']])
        page = TEMPLATE.substitute(
            url=url, title=title, description=desc, model=model, maker=maker, period=period, retrieved=retrieved,
            count=len(rows), failures=f'{failures:,}', days=f'{days:,}', rate=f'{rate:.2f}%',
            first=f'{rows[first]["drives"]:,}', latest=f'{rows[latest]["drives"]:,}',
            quarter=label(latest), recent=f'{rows[latest]["afr"]:.2f}%', open=explorer(model, latest),
            focus=label(focus), chart=''.join(chart), table=''.join(table), heading=heading,
            reading=reading(model, groups, periods), comparisons=compare(groups, model),
            source=escape(periods['2026-Q2']['source']))
        (folder / 'index.html').write_text(page, encoding='utf-8')
        links.append(f'<li><a href="./{model.lower()}/">{maker} {model}</a> · {heading}</li>')
        urls.append(url)
    return urls, ''.join(links)
