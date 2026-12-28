"""FloodWatch — core flood early-warning scoring by community.

What this tool does:
  1. Looks a community up in a built-in DEMO list of fictional
     riverine communities.
  2. Scores three risk factors from the community's recent pattern:
     rainfall in the last 7 days, river level against the danger
     level, and whether the river is rising, falling or steady —
     plus a combined pattern (heavy rain meeting a river already
     near danger level, or heavy rain with a rising river).
  3. Returns a risk score (0-100) with a risk level (SAFE / WATCH /
     WARNING / EVACUATE), an explained finding for every factor,
     plain-language "what to do now" advice, and an alert log of
     every community currently at WARNING or EVACUATE.

What it does NOT do: it never contacts a weather service, a river
gauge, a government agency or any live data source — no such public
live source is wired up here — and every community, river, rainfall
figure and river level below is fictional DEMO data. A score here
cannot predict a real flood. It only shows how an early warning
*would* be computed from real rainfall and river-level data, if that
data were available. Real flood safety decisions need the official
warnings issued by the responsible authorities in your area.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------


@dataclass
class Finding:
    """One risk factor's result (points and a plain-English explanation)."""

    factor: str
    points: int
    detail: str


@dataclass
class Community:
    """One fictional riverine community in the DEMO data set.

    All fields are invented for demonstration only. The community
    codes (e.g. "FLD-01"), community names and river names are
    fictional and do not refer to any real community, river, state,
    agency or organisation.
    """

    code: str  # fictional community code, e.g. "FLD-01" (DEMO)
    name: str  # fictional community name (DEMO)
    river: str  # fictional river name (DEMO)
    rainfall_7d_mm: float  # rainfall in the last 7 days, mm (DEMO)
    river_level_m: float  # current river level, metres (DEMO)
    danger_level_m: float  # river level at which flooding starts, metres (DEMO)
    trend: str  # "rising" | "steady" | "falling" (DEMO)


@dataclass
class Report:
    """The full flood-risk result for one community."""

    score: int  # 0-100, higher = higher flood risk
    level: str  # SAFE / WATCH / WARNING / EVACUATE
    community: Community
    findings: list[Finding] = field(default_factory=list)
    advice: list[str] = field(default_factory=list)


@dataclass
class Alert:
    """One entry in the alert log (WARNING or EVACUATE communities)."""

    community: str  # fictional community name (DEMO)
    code: str  # fictional community code (DEMO)
    level: str  # WARNING / EVACUATE
    score: int  # 0-100
    message: str  # plain-language alert message (DEMO data)


# ---------------------------------------------------------------------------
# DEMO communities (fictional data)
# ---------------------------------------------------------------------------
# *** DEMO DATA — fictional communities, rivers, rainfall and river
# levels for demonstration only. ***
# These communities, rivers and numbers do not exist. They were
# invented so the scoring and alert logic can be demonstrated and
# tested without claiming access to any real weather, river-gauge or
# government data. No real community, river, state, agency or
# organisation is named anywhere.

DEMO_COMMUNITIES: list[Community] = [
    Community(
        code="FLD-01",
        name="Ada Riverside",
        river="River Ada",
        rainfall_7d_mm=210.0,
        river_level_m=8.9,
        danger_level_m=9.0,
        trend="rising",
    ),
    Community(
        code="FLD-02",
        name="Omu Landing",
        river="River Omu",
        rainfall_7d_mm=180.0,
        river_level_m=7.6,
        danger_level_m=8.5,
        trend="rising",
    ),
    Community(
        code="FLD-03",
        name="Ibe Creekside",
        river="River Ibe",
        rainfall_7d_mm=145.0,
        river_level_m=6.8,
        danger_level_m=8.0,
        trend="rising",
    ),
    Community(
        code="FLD-04",
        name="Koro Island",
        river="River Koro",
        rainfall_7d_mm=165.0,
        river_level_m=5.2,
        danger_level_m=7.5,
        trend="steady",
    ),
    Community(
        code="FLD-05",
        name="Ada North Bank",
        river="River Ada",
        rainfall_7d_mm=110.0,
        river_level_m=4.9,
        danger_level_m=7.0,
        trend="falling",
    ),
    Community(
        code="FLD-06",
        name="Omu Farmland",
        river="River Omu",
        rainfall_7d_mm=85.0,
        river_level_m=4.1,
        danger_level_m=6.5,
        trend="rising",
    ),
    Community(
        code="FLD-07",
        name="Ibe Fishing Camp",
        river="River Ibe",
        rainfall_7d_mm=55.0,
        river_level_m=3.4,
        danger_level_m=6.0,
        trend="steady",
    ),
    Community(
        code="FLD-08",
        name="Koro Market",
        river="River Koro",
        rainfall_7d_mm=30.0,
        river_level_m=2.8,
        danger_level_m=6.0,
        trend="falling",
    ),
]


def list_communities() -> list[str]:
    """Return the community names in the DEMO data set."""
    return [community.name for community in DEMO_COMMUNITIES]


def lookup_community(value: str | None) -> Community | None:
    """Find a DEMO community by name or community code.

    Matching is case-insensitive and ignores surrounding whitespace.
    A partial community name matches only if it matches exactly one
    community (e.g. "Ada" is ambiguous and returns None). Returns
    None for empty input or no match — a miss means "not in this
    small DEMO list", not "this community is safe from flooding".
    """
    cleaned = str(value or "").strip().lower()
    if not cleaned:
        return None
    for community in DEMO_COMMUNITIES:
        if (community.name.lower() == cleaned
                or community.code.lower() == cleaned):
            return community
    matches = [c for c in DEMO_COMMUNITIES if cleaned in c.name.lower()]
    if len(matches) == 1:
        return matches[0]
    return None


# ---------------------------------------------------------------------------
# Risk factors — each scores points and explains itself
# ---------------------------------------------------------------------------
# Points are capped so the total never exceeds 100:
#   rainfall 0-35, river level 0-40, trend 0-15,
#   combined pattern 0-10  =>  max 100.

def score_rainfall(rainfall_7d_mm: float) -> tuple[int, str]:
    """Score rainfall in the last 7 days."""
    mm = max(0.0, float(rainfall_7d_mm))
    if mm < 50:
        return 0, (
            f"{mm:.0f} mm of rain in the last 7 days — light rain, "
            "not enough on its own to raise flood risk (DEMO data)."
        )
    if mm < 100:
        return 10, (
            f"{mm:.0f} mm of rain in the last 7 days — moderate rain. "
            "The ground is wetting up but the river is not yet being "
            "fed hard (DEMO data)."
        )
    if mm < 150:
        return 20, (
            f"{mm:.0f} mm of rain in the last 7 days — heavy rain. "
            "The ground is saturated and run-off is reaching the "
            "river (DEMO data)."
        )
    if mm < 200:
        return 28, (
            f"{mm:.0f} mm of rain in the last 7 days — very heavy "
            "rain. The river is receiving a lot of water and will "
            "keep rising if the rain continues (DEMO data)."
        )
    return 35, (
        f"{mm:.0f} mm of rain in the last 7 days — extremely heavy "
        "rain. The river is being fed far faster than it can drain "
        "(DEMO data)."
    )


def score_level(community: Community) -> tuple[int, str]:
    """Score the river level against the danger level.

    The margin is how far the river still is below the level at
    which flooding starts. A smaller margin means a higher score.
    """
    margin = community.danger_level_m - community.river_level_m
    level = community.river_level_m
    danger = community.danger_level_m
    if margin <= 0:
        return 40, (
            f"The river is at {level:.1f} m, AT or ABOVE the danger "
            f"level of {danger:.1f} m — flooding is expected to have "
            "started (DEMO data)."
        )
    if margin <= 0.5:
        return 32, (
            f"The river is at {level:.1f} m, only {margin:.1f} m below "
            f"the danger level of {danger:.1f} m — flooding could "
            "start with a little more rain (DEMO data)."
        )
    if margin <= 1.0:
        return 24, (
            f"The river is at {level:.1f} m, {margin:.1f} m below the "
            f"danger level of {danger:.1f} m — close enough that a "
            "heavy downpour could push it over (DEMO data)."
        )
    if margin <= 1.5:
        return 16, (
            f"The river is at {level:.1f} m, {margin:.1f} m below the "
            f"danger level of {danger:.1f} m — high, but with some "
            "room left (DEMO data)."
        )
    if margin <= 2.5:
        return 8, (
            f"The river is at {level:.1f} m, {margin:.1f} m below the "
            f"danger level of {danger:.1f} m — well below danger for "
            "now (DEMO data)."
        )
    return 0, (
        f"The river is at {level:.1f} m, {margin:.1f} m below the "
        f"danger level of {danger:.1f} m — far below danger (DEMO "
        "data)."
    )


def score_trend(trend: str) -> tuple[int, str]:
    """Score whether the river is rising, steady or falling."""
    trend = str(trend or "").strip().lower()
    if trend == "rising":
        return 15, (
            "The river is RISING — the water is still coming up, so "
            "today's level is not the worst it will be (DEMO data)."
        )
    if trend == "steady":
        return 5, (
            "The river is STEADY — it is not rising, but it is not "
            "draining away either, so the risk stays where it is "
            "(DEMO data)."
        )
    if trend == "falling":
        return 0, (
            "The river is FALLING — the water is draining away and "
            "the risk is easing (DEMO data)."
        )
    return 5, (
        f"The river trend is '{trend or 'unknown'}' — unclear, so it "
        "is treated as a small risk rather than assumed safe (DEMO "
        "data)."
    )


def score_pattern(community: Community) -> tuple[int, str]:
    """Score the combined pattern: rain and river level together.

    Two combinations add risk beyond what the single factors say:
    heavy rain while the river is already near its danger level,
    and heavy rain while the river is still rising.
    """
    margin = community.danger_level_m - community.river_level_m
    heavy_rain = community.rainfall_7d_mm >= 150
    rising = community.trend.strip().lower() == "rising"
    if heavy_rain and margin <= 0.5:
        return 10, (
            "Combined pattern: very heavy rain (150+ mm in 7 days) "
            "AND the river is within 0.5 m of its danger level — "
            "the rain has almost nowhere safe to go (DEMO data)."
        )
    if heavy_rain and rising:
        return 5, (
            "Combined pattern: very heavy rain (150+ mm in 7 days) "
            "AND the river is still rising — the water will keep "
            "coming up while the rain keeps feeding it (DEMO data)."
        )
    return 0, (
        "No risky combined pattern: heavy rain is not meeting a "
        "river that is both near danger and still rising (DEMO "
        "data)."
    )


# ---------------------------------------------------------------------------
# Combined prediction
# ---------------------------------------------------------------------------


def predict(name: str | None) -> Report | None:
    """Predict flood risk for one community (name or community code).

    Returns a Report, or None if the community is not in the DEMO
    data set (empty input also returns None).
    """
    community = lookup_community(name)
    if community is None:
        return None

    findings: list[Finding] = []
    score = 0

    points, detail = score_rainfall(community.rainfall_7d_mm)
    score += points
    findings.append(Finding("rainfall", points, detail))

    points, detail = score_level(community)
    score += points
    findings.append(Finding("river_level", points, detail))

    points, detail = score_trend(community.trend)
    score += points
    findings.append(Finding("trend", points, detail))

    points, detail = score_pattern(community)
    score += points
    findings.append(Finding("combined_pattern", points, detail))

    score = min(100, score)
    level = _level(score)
    return Report(
        score=score,
        level=level,
        community=community,
        findings=findings,
        advice=_advice(level, community),
    )


def rank_communities() -> list[Report]:
    """Predict risk for every DEMO community, highest risk first.

    Ties are broken by community name so the order is stable.
    """
    reports = [predict(community.name) for community in DEMO_COMMUNITIES]
    reports = [r for r in reports if r is not None]
    return sorted(reports, key=lambda r: (-r.score, r.community.name))


def alert_log() -> list[Alert]:
    """Build the alert log: every WARNING or EVACUATE community.

    The log is ordered highest risk first, and only covers the
    fictional DEMO data set. It is a demonstration of what an alert
    log would contain — it is not a real warning, and no real
    community is in it.
    """
    alerts: list[Alert] = []
    for report in rank_communities():
        community = report.community
        if report.level == "EVACUATE":
            alerts.append(Alert(
                community=community.name,
                code=community.code,
                level="EVACUATE",
                score=report.score,
                message=(
                    f"EVACUATE — the river at {community.name} is "
                    f"{community.river_level_m:.1f} m, only "
                    f"{community.danger_level_m - community.river_level_m:.1f} m "
                    f"below the danger level, after "
                    f"{community.rainfall_7d_mm:.0f} mm of rain in 7 "
                    "days. Leave for higher ground now (DEMO data)."
                ),
            ))
        elif report.level == "WARNING":
            alerts.append(Alert(
                community=community.name,
                code=community.code,
                level="WARNING",
                score=report.score,
                message=(
                    f"WARNING — the river at {community.name} is "
                    f"{community.river_level_m:.1f} m against a "
                    f"danger level of "
                    f"{community.danger_level_m:.1f} m, after "
                    f"{community.rainfall_7d_mm:.0f} mm of rain in 7 "
                    "days. Be ready to leave at short notice (DEMO "
                    "data)."
                ),
            ))
    return alerts


def _level(score: int) -> str:
    if score >= 60:
        return "EVACUATE"
    if score >= 40:
        return "WARNING"
    if score >= 20:
        return "WATCH"
    return "SAFE"


def _advice(level: str, community: Community) -> list[str]:
    """Plain-language "what to do now" advice for the risk level."""
    base = [
        "This score comes from fictional DEMO data — it is NOT a real "
        "flood warning. For real flood safety, follow the official "
        "warnings issued by the responsible authorities in your area.",
    ]
    if level == "EVACUATE":
        advice = [
            "LEAVE NOW for higher ground — do not wait to see if the "
            "water comes. Take your family, your documents, medicines "
            "and phone charger.",
            "Do NOT walk or drive through floodwater — even knee-deep "
            "water can knock you down or sweep a vehicle away.",
            "Move livestock and anything you cannot carry to the "
            "highest ground you can reach before you leave.",
            "Tell a neighbour or relative where you are going, and "
            "keep your phone charged so you can be reached.",
        ]
    elif level == "WARNING":
        advice = [
            "Be ready to leave at short notice — pack a bag with "
            "documents, medicines, food, water and a torch, and keep "
            "it by the door.",
            "Move valuables, food and important papers to the highest "
            "place in your home, off the floor.",
            "Move livestock and farm produce to higher ground now, "
            "while the roads are still passable.",
            "Agree with your family where you will meet and where you "
            "will go if you have to leave in a hurry.",
        ]
    elif level == "WATCH":
        advice = [
            "Keep watching the river and the rain — check the water "
            "level each morning and evening.",
            "Keep valuables and important papers off the floor and "
            "ready to move.",
            "Charge your phone and keep a torch handy, in case you "
            "need to move at night.",
            "Know your way out: the route to higher ground, and who "
            "you would call for help.",
        ]
    else:
        advice = [
            "No action needed right now — but stay alert. Floods can "
            "follow heavy rain upstream even when it has not rained "
            "where you are.",
            "Keep listening for official flood warnings, and know "
            "your route to higher ground before you ever need it.",
        ]
    if community.trend.strip().lower() == "rising":
        advice.append(
            "The river is still rising — check the level again in a "
            "few hours; today's risk may not be the worst it gets."
        )
    return advice + base
