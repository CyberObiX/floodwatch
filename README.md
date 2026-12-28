# FloodWatch

A small tool that gives riverine communities an early flood warning
from rainfall and river-level data — so a community hears the
warning before the water reaches its homes, not after. Each
community gets a risk score, a plain-language risk level, the
reasons behind the score, and "what to do now" advice, and every
community currently at WARNING or EVACUATE is listed in an alert
log.

## The problem

In riverine communities, the flood warning often arrives when the
water is already in people's homes. By then, documents are soaked,
food stores are ruined, livestock is stranded, and the roads out
are already under water. The danger is usually visible days
earlier: heavy rain upstream, a river climbing towards its danger
level, and a river that is still rising.

This tool scores those three signals — rainfall in the last 7
days, river level against the danger level, and whether the river
is rising, falling or steady — plus a combined pattern (heavy rain
meeting a river already near danger). The result is a score from
0–100 and a risk level: **SAFE**, **WATCH**, **WARNING** or
**EVACUATE**, each with plain-language advice on what to do now.

## What it checks

| Factor | Why it matters |
| --- | --- |
| Rainfall in the last 7 days | Heavy rain saturates the ground and feeds the river faster than it can drain |
| River level vs danger level | The smaller the margin to the danger level, the sooner flooding can start |
| River trend | A rising river means today's level is not the worst it will be |
| Combined pattern | Heavy rain while the river is near danger, or heavy rain while it is still rising, is worse than either alone |

## How the score is worked out

The score runs 0–100. The four factors add up to at most 100, so
there is no cap to hide behind — every point is visible in the
breakdown.

**Rainfall (0–35 points)** — rain in the last 7 days:

| Rainfall | Points |
| --- | --- |
| Under 50 mm | 0 |
| 50–99 mm | 10 |
| 100–149 mm | 20 |
| 150–199 mm | 28 |
| 200 mm or more | 35 |

**River level (0–40 points)** — margin = danger level minus
current river level:

| Margin to danger level | Points |
| --- | --- |
| More than 2.5 m below danger | 0 |
| 1.5–2.5 m below danger | 8 |
| 1.0–1.5 m below danger | 16 |
| 0.5–1.0 m below danger | 24 |
| 0–0.5 m below danger | 32 |
| At or above the danger level | 40 |

**Trend (0–15 points):** falling = 0, steady = 5, rising = 15.
An unknown trend scores 5 — unclear is treated as a small risk,
not assumed safe.

**Combined pattern (0–10 points):** very heavy rain (150+ mm in
7 days) AND the river within 0.5 m of its danger level = 10;
very heavy rain AND the river still rising = 5; otherwise 0.

**Risk levels:** SAFE (0–19), WATCH (20–39), WARNING (40–59),
EVACUATE (60+).

- **SAFE** — no action needed right now, but stay alert and know
  your route to higher ground.
- **WATCH** — keep watching the river and the rain, keep valuables
  off the floor, charge your phone, know your way out.
- **WARNING** — be ready to leave at short notice: pack a bag,
  move valuables and livestock to high ground, agree a meeting
  point with your family.
- **EVACUATE** — leave now for higher ground; do not wait, and
  never walk or drive through floodwater.

A high score means "act as if the flood is coming". It is not a
prediction that the flood *will* come, and a low score is not a
guarantee it will not.

## Install

No dependencies — Python 3.10+ standard library only.

```bash
git clone https://github.com/CyberObiX/floodwatch.git
cd floodwatch
```

## Run

**Command line — the built-in example (full ranked list, the alert
log, and one single-community detail):**

```bash
python cli.py --example
```

**Command line — one community, by name or code:**

```bash
python cli.py --community "Ada Riverside"
python cli.py --community FLD-01
```

**Command line — all communities, ranked highest risk first:**

```bash
python cli.py --community all
```

**Command line — the alert log (WARNING and EVACUATE only):**

```bash
python cli.py --alerts
```

**Command line — interactive (prompts for a community):**

```bash
python cli.py
```

**Command line — JSON output:**

```bash
python cli.py --community FLD-01 --json
```

**Web UI:**

```bash
python app.py
# open http://127.0.0.1:8026
```

## Example

```bash
$ python cli.py --example

Flood risk by community — ranked highest risk first (DEMO data)
====================================================
1. Ada Riverside (FLD-01) — 92/100 EVACUATE
2. Omu Landing (FLD-02) — 72/100 EVACUATE
3. Ibe Creekside (FLD-03) — 51/100 WARNING
4. Koro Island (FLD-04) — 41/100 WARNING
5. Omu Farmland (FLD-06) — 33/100 WATCH
6. Ada North Bank (FLD-05) — 28/100 WATCH
7. Ibe Fishing Camp (FLD-07) — 15/100 SAFE
8. Koro Market (FLD-08) — 0/100 SAFE

This ranking comes from fictional DEMO data. It cannot predict a
real flood.

Alert log — communities at WARNING or EVACUATE (DEMO data)
====================================================
[EVACUATE] Ada Riverside (FLD-01) — 92/100
         EVACUATE — the river at Ada Riverside is 8.9 m, only 0.1 m
         below the danger level, after 210 mm of rain in 7 days.
         Leave for higher ground now (DEMO data).
[EVACUATE] Omu Landing (FLD-02) — 72/100
         EVACUATE — the river at Omu Landing is 7.6 m, only 0.9 m
         below the danger level, after 180 mm of rain in 7 days.
         Leave for higher ground now (DEMO data).
[WARNING] Ibe Creekside (FLD-03) — 51/100
         WARNING — the river at Ibe Creekside is 6.8 m against a
         danger level of 8.0 m, after 145 mm of rain in 7 days. Be
         ready to leave at short notice (DEMO data).
[WARNING] Koro Island (FLD-04) — 41/100
         WARNING — the river at Koro Island is 5.2 m against a danger
         level of 7.5 m, after 165 mm of rain in 7 days. Be ready to
         leave at short notice (DEMO data).

These are DEMO alerts from fictional data, not real warnings.

--- Single-community detail (highest-risk community) ---

Ada Riverside (FLD-01) — DEMO data
Flood risk: 92/100 — EVACUATE
====================================================
River (DEMO): River Ada
  Rainfall in the last 7 days: 210 mm
  River level: 8.9 m
  Danger level: 9.0 m
  Margin to danger level: 0.1 m
  River trend: rising
[35 pts] rainfall
         210 mm of rain in the last 7 days — extremely heavy rain.
         The river is being fed far faster than it can drain (DEMO
         data).
[32 pts] river_level
         The river is at 8.9 m, only 0.1 m below the danger level of
         9.0 m — flooding could start with a little more rain (DEMO
         data).
[15 pts] trend
         The river is RISING — the water is still coming up, so
         today's level is not the worst it will be (DEMO data).
[10 pts] combined_pattern
         Combined pattern: very heavy rain (150+ mm in 7 days) AND
         the river is within 0.5 m of its danger level — the rain
         has almost nowhere safe to go (DEMO data).

What to do now:
  - LEAVE NOW for higher ground — do not wait to see if the water
    comes. Take your family, your documents, medicines and phone
    charger.
  - Do NOT walk or drive through floodwater — even knee-deep water
    can knock you down or sweep a vehicle away.
  - Move livestock and anything you cannot carry to the highest
    ground you can reach before you leave.
  - Tell a neighbour or relative where you are going, and keep your
    phone charged so you can be reached.
  - The river is still rising — check the level again in a few
    hours; today's risk may not be the worst it gets.
  - This score comes from fictional DEMO data — it is NOT a real
    flood warning. For real flood safety, follow the official
    warnings issued by the responsible authorities in your area.
```

A safe community looks very different:

```bash
$ python cli.py --community "Koro Market"

Koro Market (FLD-08) — DEMO data
Flood risk: 0/100 — SAFE
====================================================
River (DEMO): River Koro
  Rainfall in the last 7 days: 30 mm
  River level: 2.8 m
  Danger level: 6.0 m
  Margin to danger level: 3.2 m
  River trend: falling
[ 0 pts] rainfall
         30 mm of rain in the last 7 days — light rain, not enough
         on its own to raise flood risk (DEMO data).
[ 0 pts] river_level
         The river is at 2.8 m, 3.2 m below the danger level of
         6.0 m — far below danger (DEMO data).
[ 0 pts] trend
         The river is FALLING — the water is draining away and the
         risk is easing (DEMO data).
[ 0 pts] combined_pattern
         No risky combined pattern: heavy rain is not meeting a
         river that is both near danger and still rising (DEMO data).

What to do now:
  - No action needed right now — but stay alert. Floods can follow
    heavy rain upstream even when it has not rained where you are.
  - Keep listening for official flood warnings, and know your route
    to higher ground before you ever need it.
  - This score comes from fictional DEMO data — it is NOT a real
    flood warning. For real flood safety, follow the official
    warnings issued by the responsible authorities in your area.
```

All community codes, community names, river names, rainfall
figures and river levels in the examples are fictional DEMO data.
No real community, river, state, agency or organisation is named.

## Project structure

```
floodwatch/
├── checker.py             # risk engine (all logic lives here)
├── cli.py                 # command-line interface
├── app.py                 # web UI (stdlib http.server, port 8026)
├── tests/
│   └── test_checker.py
├── requirements.txt       # empty — standard library only
├── LICENSE
└── README.md
```

## Tests

```bash
python -m unittest discover -s tests -v
```

## What this cannot do

- **There is no live sensor or weather data source.** This tool
  does not connect to any rain gauge, river gauge, weather service
  or government agency. There is no live data feed in this project
  at all.
- **All community, river, rainfall and river-level data is
  fictional DEMO data.** The eight communities (FLD-01 to FLD-08)
  and their rivers (River Ada, River Omu, River Ibe, River Koro)
  do not exist. No real community, river, state, agency or
  organisation is named anywhere in this project, and no real
  place is described as being at any specific flood risk.
- **It must never be relied on for real flood safety decisions.**
  A score of 92/100 does not mean a flood is coming, and a score
  of 0/100 does not mean a community is safe. The tool only shows
  how an early warning *would* be computed from real rainfall and
  river-level data, if that data were available. For real flood
  safety, follow the official warnings issued by the responsible
  authorities in your area.
- **It cannot tell you when a flood will happen, how high the
  water will get, or how long it will last.** The scoring uses a
  7-day rainfall total and a single river-level reading, not live
  conditions, upstream rain, dam releases, or tide and drainage
  data.
- **The alert log is a demonstration, not a warning system.** The
  alerts in it are generated from the same fictional DEMO data,
  and nobody is actually alerted by this tool.

## Notes and limits

- The scoring bands are fixed: rainfall 0–35 points, river level
  0–40, trend 0–15, combined pattern 0–10, for a maximum of 100.
  They are a demonstration of how such a score could be built, not
  a calibrated model.
- Community lookup is by exact name, community code, or a partial
  name that matches exactly one community. An ambiguous partial
  name (for example "Ada", which matches two communities) is
  rejected rather than guessed.
- Everything runs locally. Nothing you enter is sent anywhere.

## License

MIT — see [LICENSE](LICENSE).
