"""Fictional sample reports. Localities, people and coordinates are invented for demonstration."""
from datetime import datetime, timedelta, timezone

from services.report_service import submit_report

PLACES = {
    "market": ("Market Road, Maple Ward", 21.14620, 79.08850),
    "station": ("Station Lane, River Ward", 21.15310, 79.09640),
    "school": ("School Street, Hill Ward", 21.13950, 79.08010),
    "park": ("Park Avenue, Lake Ward", 21.15020, 79.07720),
}
R, W, D, E, S, P, I, O = (
    "Road Damage and Potholes", "Waste Management", "Drainage and Waterlogging",
    "Streetlight and Electricity", "Water Supply", "Public Safety",
    "Public Infrastructure", "Other")

# (place, category, days ago, final status, title, description)
REPORTS = [
    ("market", R, 40, "In Progress", "Large pothole on Market Road", "A large deep pothole on Market Road near the vegetable stalls. Two wheelers skid while avoiding it."),
    ("market", R, 24, "Under Review", "Deep pothole near market stalls", "Deep pothole on Market Road beside the vegetable stalls is damaging two wheelers and causing skids."),
    ("market", R, 9, "Submitted", "Potholes again on Market Road", "Potholes have opened again on Market Road near the stalls after rain. Vehicles swerve to avoid them."),
    ("market", W, 33, "Resolved", "Garbage overflowing at market corner", "The garbage bin at the market corner is overflowing and waste is spread on the footpath with a bad smell."),
    ("market", W, 12, "Assigned", "Overflowing garbage bin near market", "Garbage bin near the market corner overflowing again for several days, waste on footpath and strong smell."),
    ("market", D, 5, "Submitted", "Blocked drain flooding the lane", "The drain behind the market is blocked and water floods the lane after every rain."),
    ("market", E, 18, "Resolved", "Streetlight not working at market gate", "The streetlight at the market gate has not been working for a week."),
    ("station", E, 30, "Resolved", "Two streetlights out on Station Lane", "Two streetlights on Station Lane are not working and the stretch is very dark at night."),
    ("station", E, 6, "Under Review", "Dark stretch with broken streetlights", "Streetlights broken on Station Lane near the station, completely dark and unsafe for walkers."),
    ("station", E, 3, "Submitted", "Exposed live wire on pole", "An exposed live wire is hanging from a pole on Station Lane close to the bus stop."),
    ("station", D, 28, "Resolved", "Waterlogging outside station exit", "Water stays stagnant outside the station exit for days after rain."),
    ("station", D, 8, "In Progress", "Stagnant water at station exit", "Waterlogging at the station exit again, stagnant water and mosquitoes."),
    ("station", I, 21, "Assigned", "Broken bus shelter roof", "The bus shelter roof on Station Lane is broken and passengers have no cover."),
    ("station", R, 15, "Resolved", "Cracked road surface near crossing", "The road surface near the pedestrian crossing is cracked and uneven."),
    ("school", S, 14, "In Progress", "No water supply for three days", "There has been no water supply on School Street for three days. Families are buying water."),
    ("school", S, 11, "Under Review", "Water pipeline leaking near school", "A water pipeline is leaking continuously near the school and the road stays wet."),
    ("school", D, 19, "Assigned", "Open manhole beside school", "An open manhole beside the school entrance is dangerous for children walking past."),
    ("school", P, 7, "Submitted", "Speeding vehicles at school crossing", "Vehicles speed through the school crossing and it feels unsafe when classes end."),
    ("school", W, 26, "Rejected", "Waste pile behind school wall", "Construction waste has been dumped behind the school wall."),
    ("school", R, 36, "Resolved", "Damaged speed breaker", "The speed breaker outside the school is damaged and has sharp broken edges."),
    ("park", I, 22, "Under Review", "Broken benches in the park", "Several benches in the park are broken and have exposed nails."),
    ("park", I, 4, "Submitted", "Playground swing is damaged", "The swing in the park playground has a damaged chain."),
    ("park", E, 13, "Resolved", "Park lamp flickering", "The lamp near the park entrance keeps flickering through the evening."),
    ("park", W, 2, "Submitted", "Litter around park gate", "Litter and food waste are lying around the park gate after the weekend."),
    ("park", O, 10, "Submitted", "Loud noise from loudspeakers", "Loudspeakers play late at night close to the residential block."),
]
FLOW = ["Submitted", "Under Review", "Assigned", "In Progress", "Resolved"]


def load_demo(db) -> int:
    """Adds sample records once. Never touches reports submitted by users."""
    if db.count_demo():
        return 0
    start = datetime.now(timezone.utc)
    jitter = {}
    for place, category, days, status, title, description in sorted(REPORTS, key=lambda r: -r[2]):
        name, lat, lon = PLACES[place]
        n = jitter[place] = jitter.get(place, -1) + 1
        created = start - timedelta(days=days)
        result = submit_report(
            db, title=title, description=description, location=name, category=category,
            latitude=round(lat + (n % 3) * 0.00025, 5), longitude=round(lon + (n % 4) * 0.00022, 5),
            consent=False, is_demo=True, created_at=created.isoformat(timespec="seconds"),
            block_resubmit_minutes=0)
        steps = ["Rejected"] if status == "Rejected" else FLOW[1:FLOW.index(status) + 1]
        for i, step in enumerate(steps, 1):
            ts = min(created + timedelta(hours=8 * i), start).isoformat(timespec="seconds")
            note = {"Resolved": "Sample resolution: marked complete in demo data.",
                    "Rejected": "Sample reason: outside the scope of this demo ward."}.get(step, "")
            db.update_status(result["id"], step, "Sample Admin (demo)", note, ts)
    return len(REPORTS)
