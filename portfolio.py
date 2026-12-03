"""Deterministic portfolio analytics. The LLM never does arithmetic: it calls these."""
import csv
from collections import defaultdict
from pathlib import Path

DATA = Path(__file__).parent / "data" / "holdings.csv"
GROUP_FIELDS = ("account", "asset_class", "sector")


def load(path=DATA):
    rows = []
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            r["quantity"] = float(r["quantity"])
            r["price"] = float(r["price"])
            r["cost_basis"] = float(r["cost_basis"])
            r["market_value"] = round(r["quantity"] * r["price"], 2)
            rows.append(r)
    return rows


def total_value(rows):
    return round(sum(r["market_value"] for r in rows), 2)


def allocation(rows, by):
    if by not in GROUP_FIELDS:
        raise ValueError(f"by must be one of {GROUP_FIELDS}")
    totals = defaultdict(float)
    for r in rows:
        totals[r[by]] += r["market_value"]
    grand = total_value(rows)
    return sorted(
        ({by: k, "market_value": round(v, 2), "weight_pct": round(100 * v / grand, 2)} for k, v in totals.items()),
        key=lambda x: -x["market_value"],
    )


def top_holdings(rows, n=5):
    grand = total_value(rows)
    ranked = sorted(rows, key=lambda r: -r["market_value"])[:n]
    return [
        {"ticker": r["ticker"], "name": r["name"], "account": r["account"],
         "market_value": r["market_value"], "weight_pct": round(100 * r["market_value"] / grand, 2)}
        for r in ranked
    ]


def unrealized_gains(rows, account=None):
    sel = [r for r in rows if account is None or r["account"] == account]
    out = [
        {"ticker": r["ticker"], "account": r["account"], "cost_basis": r["cost_basis"],
         "market_value": r["market_value"], "gain": round(r["market_value"] - r["cost_basis"], 2),
         "gain_pct": round(100 * (r["market_value"] - r["cost_basis"]) / r["cost_basis"], 2)}
        for r in sel
    ]
    return {"positions": sorted(out, key=lambda x: -x["gain"]),
            "total_gain": round(sum(p["gain"] for p in out), 2)}


def concentration_flags(rows, single_pct=10.0, sector_pct=25.0):
    """Positions or sectors above a risk threshold, the kind of check an advisor runs before a client review."""
    return {
        "positions_over_threshold": [h for h in top_holdings(rows, len(rows)) if h["weight_pct"] > single_pct],
        "sectors_over_threshold": [s for s in allocation(rows, "sector") if s["weight_pct"] > sector_pct],
        "thresholds": {"single_position_pct": single_pct, "sector_pct": sector_pct},
    }
