# infiniteworld

An interactive chart of swimming water quality at 17 lake and river sites in the Australian Capital Territory, alongside local rainfall.

**View it:** https://timescience.github.io/infiniteworld/

## What it shows

Enterococci (faecal bacteria) test results from October 2018 to 22 December 2026.

- **Season grid:** every site by week, coloured by that week's highest reading.
- **Site chart:** dated readings for one site against the 200 limit, for one season or all of them.
- **Rain timeline:** daily rain above each site's readings, with rain events shaded. The season grid also shows rain in the 3 days up to each week's main test.

A rain event is a run of days with 1 mm or more, allowing one dry day in between. Each daily total covers the 24 hours to 9 am.

| Colour | Enterococci per 100 mL |
|---|---|
| Blue | 200 or less (within the limit) |
| Orange | Over 200 (unsafe) |
| Red | Over 1,000 (unsafe) |

The 200 limit is the ACT closure level for swimming. The 1,000 break is not an official threshold. It was added to show severity.

## Before you swim

The page is a snapshot taken on 28 December 2026 and does not update itself. Check the [ACT Government status page](https://www.cityservices.act.gov.au/news/news-and-events-items/water_quality_in_our_lakes_and_ponds) for current closures, especially after rain.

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

### Known gaps

- No results were found for 2020-21.
- 2023-24 is missing. The dataset with that label (hvvc-js2n) holds results from the 2024-25 season.
- Lake Burley Griffin is not included. The National Capital Authority monitors it separately.
- Blue-green algae is not included.
- River sites also receive water from rain far upstream, which the local gauges do not show.
- Rain is included for mid-August to early May only.
- The portal does not state units. Values are assumed to be colony-forming units per 100 mL.
- Follow-up tests after high readings raise the share of tests over the limit.

## Running it locally

Open `index.html` in a browser. The page is a single file with the data built in, so there is nothing to install or build.
