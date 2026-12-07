"""Observed patterns computed from database records only."""
import pandas as pd

import config
from services import duplicate_service


def frame(issues: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(issues)
    if not df.empty:
        df["created"] = pd.to_datetime(df["created_at"], utc=True, format="ISO8601")
        df["is_open"] = ~df["status"].isin(config.CLOSED_STATUSES)
    return df


def metrics(df: pd.DataFrame) -> dict:
    if df.empty:
        return {"total": 0, "open": 0, "high": 0, "resolved": 0, "rate": 0.0}
    resolved = int((df["status"] == "Resolved").sum())
    # Rejected and duplicate reports are not counted against the resolution rate.
    actionable = int((~df["status"].isin(["Rejected", "Duplicate"])).sum())
    return {"total": len(df), "open": int(df["is_open"].sum()),
            "high": int((df["is_open"] & df["priority"].isin(["High", "Critical"])).sum()),
            "resolved": resolved, "rate": resolved / actionable if actionable else 0.0}


def area_patterns(df: pd.DataFrame, minimum: int = 2) -> list[dict]:
    """Same locality and category reported repeatedly (rejected reports excluded)."""
    if df.empty:
        return []
    live = df[df["status"] != "Rejected"].copy()
    live["area"] = live["location"].str.split(",").str[-1].str.strip()
    out = []
    for (area, category), g in live.groupby(["area", "category"]):
        if len(g) >= minimum:
            out.append({"area": area, "category": category, "count": len(g),
                        "open": int(g["is_open"].sum()), "ids": g["id"].tolist()})
    return sorted(out, key=lambda x: (x["open"], x["count"]), reverse=True)


def observations(df: pd.DataFrame, matches: list[dict]) -> list[dict]:
    if df.empty:
        return []
    out = []
    for p in area_patterns(df)[:4]:
        out.append({
            "observed": f"{p['category']}: {p['count']} reports in {p['area']}, "
                        f"{p['open']} still open.",
            "action": "Consider reviewing these reports together for a possible recurring "
                      "infrastructure issue.", "ids": p["ids"]})
    urgent = df[df["is_open"] & df["priority"].isin(["High", "Critical"])]
    if len(urgent):
        out.append({"observed": f"{len(urgent)} high or critical priority report(s) are unresolved.",
                    "action": "Review these first and confirm details on the ground.",
                    "ids": urgent["id"].tolist()})
    groups = duplicate_service.clusters(matches)
    if groups:
        out.append({"observed": f"{len(groups)} cluster(s) of textually similar reports exist; "
                                f"the largest has {len(groups[0])}.",
                    "action": "Confirm or reject the suggested matches in the Admin Console.",
                    "ids": groups[0]})
    return out


def stats_payload(df: pd.DataFrame) -> dict:
    return {"metrics": metrics(df),
            "open_by_category": df[df["is_open"]]["category"].value_counts().to_dict(),
            "open_by_priority": df[df["is_open"]]["priority"].value_counts().to_dict(),
            "repeated_areas": [{k: p[k] for k in ("area", "category", "count", "open")}
                               for p in area_patterns(df)[:6] if p["count"] >= 2],
            "contains_sample_data": bool(df["is_demo"].any())}
