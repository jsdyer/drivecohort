"""Publish one crawlable index with separate production and daily archive tables."""
from html import escape
import json
from urllib.parse import urlencode

from model_profiles import render

BASE = 'https://coolcode.ca/drivecohort/'


def model_link(model):
    return f'<a href="../?{urlencode({"model": model})}#fleet">{escape(model)}</a>'


def publish(stage):
    archive=json.loads((stage/'data/inventory.json').read_text())
    dataset=json.loads((stage/'data/cohorts.json').read_text())
    quarters=dataset['quarters']
    models={}
    for quarter in quarters:
        for row in quarter['rows']:
            models.setdefault(row['model'],[]).append((quarter['id'],row))
    production=[]
    for model,entries in sorted(models.items()):
        quarter,row=entries[-1]
        production.append(f'<tr><th scope="row">{model_link(model)}</th><td>{escape(row["maker"])}</td>'
                          f'<td>{row["tb"]} TB</td><td>{len(entries)}</td><td>{quarter}</td></tr>')
    daily=[]
    for row in archive['rows']:
        daily.append(f'<tr><th scope="row">{model_link(row["model"])}</th><td>{row["days"]:,}</td>'
                     f'<td>{row["failures"]:,}</td><td>{row["drives"]:,}</td></tr>')
    target=stage/'models'
    target.mkdir()
    urls, profile_links = render(target, dataset, BASE)
    period=escape(archive['period'])
    page=f'''<!doctype html><html lang="en-CA"><head><meta charset="utf-8">
<meta name="theme-color" content="#11171d">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Backblaze drive model directory and quarterly coverage · Drive Cohort</title>
<meta name="description" content="Find Backblaze hard drive models with published quarterly rates and browse additional drive labels, including SSDs, in the daily archive.">
<link rel="icon" href="../platter.svg" type="image/svg+xml">
<link rel="canonical" href="{BASE}models/"><link rel="stylesheet" href="../style.css">
<script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script></head>
<body><main><nav><a href="/">CoolCode</a><a href="../">Drive Cohort</a><a href="#daily">Daily inventory</a></nav>
<h1>Drive model directory</h1><p>Select a model for its records or <a href="../#fleet">filter by capacity and model name</a>.</p>
<section class="panel" id="profiles"><h2>16 TB model histories</h2>
<p>Compare quarterly failure rates and fleet sizes. Each profile includes a downloadable history.</p>
<ul class="profiles">{profile_links}</ul></section>
<section class="panel"><h2>Quarterly production tables · {len(models)} models</h2>
<p>Backblaze reports qualifying models each quarter. The count shows how many indexed quarters include each model. Coverage can have gaps.</p>
<div class="overflow" tabindex="0" role="region" aria-label="Production models"><table>
<thead><tr><th>Model</th><th>Maker</th><th>Size</th><th>Quarters</th><th>Latest appearance</th></tr></thead>
<tbody>{''.join(production)}</tbody></table></div></section>
<section id="daily" class="panel"><h2>{period} daily inventory · {len(daily)} labels</h2>
<p>These labels come from all daily files in the <a href="https://www.backblaze.com/cloud-storage/resources/hard-drive-test-data">Backblaze archive</a> retrieved {escape(archive['retrieved'])}. Some also appear above. Several labels can describe the same hardware and generic names can cover different devices.</p>
<p>One observed drive contributes one drive-day per day. The final column counts drives on the last day of the quarter. Small samples, mixed workloads and different observation periods make failure counts unsuitable for ranking models.</p>
<div class="overflow" tabindex="0" role="region" aria-label="Daily archive labels"><table>
<thead><tr><th>Recorded label</th><th>Drive-days</th><th>Failure flags</th><th>Final day</th></tr></thead>
<tbody>{''.join(daily)}</tbody></table></div></section></main><footer>By Jeffrey Dyer · Data from Backblaze</footer></body></html>'''
    (target/'index.html').write_text(page,encoding='utf-8')
    entries = ''.join(f'<url><loc>{escape(url)}</loc></url>' for url in (BASE, BASE+'models/', *urls))
    (stage/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        f'{entries}</urlset>\n')
