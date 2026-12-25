# Drive Cohort

Look up an exact disk model, inspect the quarterly failures and exposure behind its annualized failure rate, and compare readings from two local SMART reports. [Open Drive Cohort](https://coolcode.ca/drivecohort/)

<!-- coolcode:guide -->
Compare two groups of 12 TB Seagate drives. In Q1 2025 the group with 24 failures had 11.8 times the failure rate of the group with 26. Switch to **Equal time**, try another quarter, then select either model number for the original figures. Filter the directory by capacity or compare two local smartctl JSON reports.
<!-- /coolcode:guide -->

## Which hard drives failed more often?

[Count failures](https://coolcode.ca/drivecohort/?pair=2025-Q1&view=count#matchup), then change to [Equal time](https://coolcode.ca/drivecohort/?pair=2025-Q1&view=rate#matchup). The two groups below come from [Backblaze’s Q1 2025 production table](https://www.backblaze.com/blog/wp-content/uploads/2025/05/Drive-Stats_Q12025_Quarterly.png). Drive-days add up the observation time across all drives in a group.

| 12 TB Seagate model | Failures | Drive-days | Failures per 100,000 drive-days | Average age in months |
|---|---:|---:|---:|---:|
| ST12000NM0007 | 24 | 92,483 | 25.95 | 64 |
| ST12000NM001G | 26 | 1,186,197 | 2.19 | 49.4 |

The first group had fewer failures but a higher failure rate in all seven quarters from Q1 2025 through [Q3 2026](https://www.backblaze.com/blog/backblaze-drive-stats-for-q3-2026/#tablepress-106). It also had a higher average age in each of those quarters. The data cannot isolate the effect of model, age, workload or other factors. They describe one operator’s fleet and do not predict a home drive’s life.

- Each equal-time bar shows failures ÷ drive-days × 100,000. The opening ratio uses unrounded counts, (24 × 1,186,197) ÷ (26 × 92,483) ≈ 11.84. A rate of zero means no failures observed in that group over the reported time.
- Select a quarter or choose **Try two other models**. Only quarters with valid rows for both exact models enter the comparison. Ties do not count as reversals. Each view shares a zero baseline, with a scale set by the larger value in that view.
- Copy **Link to this comparison** to keep the quarter, metric and optional pair of public model names. Reading local reports leaves this link unchanged. The default pair is defined in `web/matchup-model.mjs`.
- Every production row now includes the average age reported by Backblaze, in months. The four verified 2025 chart transcriptions include this column. In 2026 the importer recognizes the reviewed header changes for age, failures and AFR and checks drive totals when supplied. The 2026-Q3 edition has 31 rows, 369,682 drives at quarter end, 32,898,129 drive-days and 1,170 failures.

## Reading the display

The main panel shows the selected model and quarter. Its orange rate matches the outlined bar and marked table row below. Steel blue bars show other quarters on the same scale. A dashed track means no published rate. A reported zero has a numeric label. The wider daily archive follows the quarterly table and includes models with no published quarterly rate. Printed pages use a light background.

## Fleet records

[Open the Q2 2025 example](https://coolcode.ca/drivecohort/?model=ST12000NM0007&quarter=2025-Q2#fleet). Select a bar to inspect its numerator, denominator and original table. The combined AFR pools failures and drive-days across available quarters, excluding gaps. The scale resets for each model. Use the result link to share only the public model and quarter. Reading a local report never updates the address.

The Q3 2026 edition covers 34 exact models and 219 model-quarter observations from January 1, 2025 through September 30, 2026. Choose a quarter to see the published annualized failure rate (AFR), drive-days, failures and count at quarter end. Each table link opens the original Backblaze chart or HTML table. The data panel shows the source period, retrieval date and coverage independently. Missing models and missing quarters are marked explicitly. The comparisons retain variants such as MG08ACA16TE and MG08ACA16TEY.

Backblaze counts one drive-day per observed drive per day. AFR is failures divided by drive-days, multiplied by 365 and expressed as a percentage. The published quarterly tables cover qualifying production models. Fleet size, operating conditions and age can change between periods. The data describe fleet experience and cannot establish an individual disk’s chance of imminent failure.

Backblaze supplies the data. Its reuse terms require attribution, assign responsibility to anyone using the data, permit sale of derivative works, and prohibit selling the data itself. [Source data, methodology, and terms](https://www.backblaze.com/cloud-storage/resources/hard-drive-test-data)

## 16 TB histories

The [model directory](https://coolcode.ca/drivecohort/models/#profiles) links to four static histories. [Seagate ST16000NM001G](https://coolcode.ca/drivecohort/models/st16000nm001g/) illustrates how exposure changes the meaning of a failure count. [Toshiba MG08ACA16TEY](https://coolcode.ca/drivecohort/models/mg08aca16tey/) isolates the effect of one unusual quarter. [MG08ACA16TE](https://coolcode.ca/drivecohort/models/mg08aca16te/) shows why the exact suffix matters. [WDC WUH721816ALE6L4](https://coolcode.ca/drivecohort/models/wuh721816ale6l4/) compares two first halves with similar drive-days.

Each build derives the headline, linked chart and quarterly CSV from the full production history. The shared comparison keeps Q1 2025 through Q2 2026 fixed so all models cover the same six quarters. The average ages in months are from the [Q2 2026 production table](https://www.backblaze.com/blog/backblaze-drive-stats-for-q2-2026/#tablepress-96) only. The Toshiba note uses [Backblaze’s follow-up](https://www.backblaze.com/blog/backblaze-drive-stats-for-2025/) for context. Later published production quarters extend the model histories automatically. Missing model rows stay out of the totals.

To change this selection, review each exact label, quarter, age and comparison against the original tables. Update the named models, reading and validation in `scripts/model_profiles.py`, the comparison heading in `scripts/model_profile.html` and the regression cases. Run the development checks below. The directory builder adds the selected routes to the sitemap. Keep earlier published addresses stable.

## Wider daily inventory

The [drive model directory](https://coolcode.ca/drivecohort/models/) lists both populations and is included in the project sitemap. The Q2 2026 raw snapshot adds 48 inventory-only entries to the 34 models in the original production history. The combined browser has 82 entries. The underlying daily files contain 81 distinct labels, some of which also occur in the production tables. Two spellings map to the same WDC model and retain separate totals. Generic labels can cover more than one hardware variant. The directory counts entries rather than verified unique products.

The archive covers all 91 days and 31,968,003 drive-days. Each label shows failure flags and the number of drives in the June 30 file. Approximate decimal capacity uses the most frequent positive reported byte size. The broader population can include boot drives, SSDs, virtual devices, testing and small groups. Exposure varies enormously. No raw rate enters the production chart or pooled calculation.

The production series refreshes monthly. The wider archive is a separately dated, manually reviewed snapshot to avoid downloading gigabytes on every check. To replace it, download a complete quarterly ZIP from Backblaze, verify its published checksum and run the following from the repository root, substituting the quarter, archive path and actual UTC retrieval date.

```sh
python3 scripts/raw_snapshot.py 2026-Q2 data_Q2_2026.zip --retrieved 2026-12-04 --jobs 4 > inventory.new.json
```

After a successful run, review the totals and labels, then replace web/data/inventory.json with the new output. Review the example and figures above and update the browser test if its example disappears. Run the development checks below and push to main. The build generates models/index.html and sitemap.xml offline. The JSON preserves the archive URL and SHA-256 digest. The importer checks the full calendar, dates, binary failure flags and duplicate model/serial combinations each day. Only model aggregates are published. Use one worker on memory-constrained systems.

## Local report comparison

Save a JSON report using the appropriate smartctl device path, for example `smartctl -a -j /dev/sda > earlier.json`. Select that file and, optionally, a second report. The page compares available power-on time, temperature, power cycles, selected ATA raw attributes, and selected NVMe fields. Changes in NVMe spare and wear percentages are expressed in percentage points. A dash means that a reading was absent. Vendor-specific ATA raw units and counter resets can complicate interpretation.

The browser matches the complete model after normalizing capitalization, whitespace and an optional separate manufacturer name. Device suffixes are preserved. Two reports with different models or different available serial numbers cannot generate a same-disk change. If either serial is missing, the page requires confirmation of the device identity before showing changes. The interface never displays serials. It reads local files in memory, sends no report content to a server and stores nothing across page loads. Clear reports releases the parsed readings.

## Source updates

The four 2025 source tables were published as images. Their CSV transcriptions live in `sources/`. The manifest includes the official chart URLs and SHA-256 digests. Beginning in 2026, the importer reads the quarterly HTML table in its original section and checks the row sums against official totals. It validates the displayed AFR against each numerator and denominator. The first-day-of-period and last-day-of-period values describe the quarter. The retrieval date records the UTC date of a successful check.

`python3 scripts/refresh.py` discovers new quarterly articles through Backblaze’s [Drive Stats archive](https://www.backblaze.com/blog/category/hard-drive-stats/), checks every edition and builds compact public JSON. The scheduled workflow checks monthly for new quarterly releases. A changed historical chart, unrecognized table or failed reconciliation stops the refresh before it can replace the deployed snapshot. If Backblaze changes a chart, review the transcription and totals before updating its digest.

## Offline raw-data aggregation

Download a quarter ZIP from Backblaze. Run `python3 scripts/aggregate_raw.py 2025-Q2 data_Q2_2025.zip > raw-cohorts.csv`. This streams the daily CSVs and counts model observations, observed failures and drives present on the final day of the quarter. It requires every day, verifies dates and rejects duplicate exact-model/serial combinations within a day. It writes only per-model aggregates. The raw archive includes testing and low-exposure models. The website keeps these populations separate and only displays annualized rates from the reviewed production tables.

## Development

Use Python 3.11+ and Node 20+. Run `node --test tests/*.test.mjs`, `python3 -m unittest discover -s tests -v` and `python3 scripts/build.py`. Serve the resulting directory with `python3 -m http.server --directory dist`. The standard library builds the site without network access. Install the test-only dependencies from `tests/browser-requirements.txt` and run `python3 -m playwright install chromium` followed by `python3 tests/browser_smoke.py` for the full browser check. Main builds publish to GitHub Pages after validation.

<!-- schedule-reliability -->
## Schedule reliability

GitHub Actions schedules refreshes through [refresh.yml](.github/workflows/refresh.yml). GitHub can disable public schedules after 60 days of inactivity. The weekly [schedule guard](.github/workflows/schedule-guard.yml) asks GitHub to keep the listed workflows and the guard itself enabled. It can restore workflows disabled for inactivity, respects manual disables and never collects data.

The [CoolCode VPS watchdog](https://github.com/jsdyer/jsdyer.github.io/tree/main/services/refresh-watchdog) checks the central registry every five minutes. With GitHub App access, it can request an overdue run through GitHub Actions after a grace period. A dispatch alone does not confirm publication. Compare the [run history](https://github.com/jsdyer/drivecohort/actions) with the [published freshness data](https://coolcode.ca/drivecohort/data/status.json).
<!-- /schedule-reliability -->
