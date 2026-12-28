# infiniteworld

An interactive chart of swimming water quality at 28 lake and river sites in the Australian Capital Territory, alongside local rainfall.

**View it:** https://timescience.github.io/infiniteworld/

## What it shows

Enterococci (faecal bacteria) test results from October 2018 onwards.

- **Season grid:** every site by week, grouped by water body and coloured by that week's highest reading.
- **Site chart:** dated readings for one site against the 200 limit, for one season or all of them.
- **Water body comparison:** choose a water body to see every site in it on one chart, one line per site.
- **After rain:** a short write-up of how long bacteria counts stay high after rain. It was done on 28 December 2026 and does not update.
- **Analysis tab:** a short scientific write-up of the methods, results, checks and limitations behind that advice.
- **Blue-green algae:** switch the chart's measure to see cell counts for Lake Burley Griffin, Lake Ginninderra and Lake Tuggeranong.
- **Zoom:** drag across the chart, use the buttons, or enter dates.
- **Rain timeline:** daily rain above each site's readings, with rain events shaded. The season grid also shows rain in the 3 days up to each week's main test.

A rain event is a run of days with 1 mm or more, allowing one dry day in between. Each daily total covers the 24 hours to 9 am standard time (10 am daylight time).

| Colour | Enterococci per 100 mL |
|---|---|
| Blue | 200 or less (within the limit) |
| Orange | Over 200 (over the safe limit) |
| Red | Over 1,000 (far over) |

The limit is the [ACT guideline](https://www.act.gov.au/__data/assets/pdf_file/0005/2189210/Recreational-Water-Quality-ACT-Guidelines.pdf) of 200 per 100 mL. One result over it does not close a site by itself. It prompts a retest, and the site is normally closed if the retest is also over. The ACT status shown with each reading is the pass or fail in the source data.

The 1,000 break is not an official threshold. It was added to show severity.

## Before you swim

The page shows the most recent published results, which can be several days old. Check the [ACT Government status page](https://www.cityservices.act.gov.au/news/news-and-events-items/water_quality_in_our_lakes_and_ponds) for current closures, especially after rain.

## Data

Source: ACT Government open data portal, "Recreational Lakes and Rivers" compliance datasets.

| Season | Dataset |
|---|---|
| 2018-19 | [yh26-d6mg](https://www.data.act.gov.au/d/yh26-d6mg) |
| 2019-20 | [m957-ddr6](https://www.data.act.gov.au/d/m957-ddr6) |
| 2021-22 | [6tvx-yfjq](https://www.data.act.gov.au/d/6tvx-yfjq) |
| 2022-23 | [wt85-2h3g](https://www.data.act.gov.au/d/wt85-2h3g) |
| 2024-25 | [qe44-c3i9](https://www.data.act.gov.au/d/qe44-c3i9) and [hvvc-js2n](https://www.data.act.gov.au/d/hvvc-js2n) |
| 2025-26 | [d5yq-p2z3](https://www.data.act.gov.au/d/d5yq-p2z3) |
| 2026-27 | [h2te-g7yz](https://www.data.act.gov.au/d/h2te-g7yz) |

Rainfall comes from the Bureau of Meteorology's [Water Data Online](https://www.bom.gov.au/waterdata/). Each site uses the median of its five nearest reliable gauges, all within about 11 km. Three gauges were left out because they had implausible extremes or agreed poorly with their neighbours.

The data belongs to the agencies that published it. This repository's licence does not cover it.

### Lake Burley Griffin

The National Capital Authority (NCA) tests this lake separately and publishes [weekly results as PDFs](https://www.nca.gov.au/environment/lake-burley-griffin/water-quality). Its counts were copied from those files for September to April, from October 2021 to 21 December 2026.

- **No automatic updates:** the NCA site refuses automated requests, so new weeks have to be added to `data/readings.csv` by hand. Use the site ids in `data/config.json`, and put `Retest` in the `act_pass` column for a sample taken after the main test day.
- **Retests:** when a site was retested, the PDF often shows only the later result. The first one is probably over the limit but is not shown, so shares for this lake are minimums.
- **Missing weeks:** 2022-23 has one week, and some weeks are missing from other seasons.
- **Left out:** 14 February 2022, because its figures were identical to the week before.

### Blue-green algae

Cell counts are in `data/algae.csv` and are added by hand.

- **Lake Burley Griffin:** total blue-green algae (cells/mL), biovolume and the NCA's proposed alert level, from the same weekly PDFs as the bacteria counts. Only the 2026-27 season has been copied in.
- **Lakes Ginninderra and Tuggeranong:** Cyanophyta counts from the ACT [lakes and rivers water quality dataset](https://www.data.act.gov.au/d/kcii-s5em), from July 2018. That program sampled 6 to 8 times a year at two points per lake and ran to December 2025, so no new results are expected.
- **Colours:** Lake Burley Griffin points use the NCA's alert level. The other lakes use the guideline's cell-count levels (5,000 and 50,000 cells/mL), which can differ from the official alert because that also depends on species, biovolume and scum.
- **Rivers:** not included. They are sampled too rarely to chart.

### Known gaps

- No results were found for 2020-21.
- 2023-24 is missing. The dataset with that label (hvvc-js2n) holds results from the 2024-25 season.
- River sites are also strongly affected by rain far upstream, which the local gauges do not show.
- Rain is included for mid-August to early May only.
- The portal does not state units. The ACT guideline uses colony-forming units per 100 mL.
- Follow-up tests after high readings raise the share of tests over the limit.

## How it updates

A scheduled GitHub Action (`.github/workflows/update.yml`) runs once a day. It runs `scripts/update.py`, which:

1. Fetches water quality results from the ACT open data portal, including new seasons as they are added.
2. Fetches daily rainfall from BOM Water Data Online, using the ACT portal to fill gaps.
3. Saves the data in `data/` and rebuilds `index.html` from `scripts/template.html`.

If the water quality source fails, nothing changes and the run is marked as failed. If only rainfall fails, the page updates with the rainfall already stored and logs a warning.

To update by hand, open the **Actions** tab, choose **Update data and page**, then **Run workflow**. To change the design, edit `scripts/template.html`, not `index.html`.

New swim sites are skipped with a warning until they are added to `data/config.json`.

## Running it locally

Open `index.html` in a browser. The page is a single file with the data built in, so there is nothing to install or build. To refresh the data, run `python3 scripts/update.py`. It needs Python 3.9 or later and no other packages.
