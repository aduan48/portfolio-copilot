"""Offline tests for the analytics layer (no API key needed). Run: python test_portfolio.py"""
import portfolio

rows = portfolio.load()
total = portfolio.total_value(rows)

assert abs(total - sum(r["quantity"] * r["price"] for r in rows)) < 0.01
for field in portfolio.GROUP_FIELDS:
    alloc = portfolio.allocation(rows, field)
    assert abs(sum(a["market_value"] for a in alloc) - total) < 0.01
    assert abs(sum(a["weight_pct"] for a in alloc) - 100) < 0.1
assert portfolio.top_holdings(rows, 1)[0]["ticker"] == "PE-FUND-II"
gains = portfolio.unrealized_gains(rows, "Cash")
assert gains["total_gain"] == 0 and len(gains["positions"]) == 1
flags = portfolio.concentration_flags(rows, single_pct=100, sector_pct=100)
assert flags["positions_over_threshold"] == [] and flags["sectors_over_threshold"] == []
try:
    portfolio.allocation(rows, "ticker")
    raise AssertionError("expected ValueError")
except ValueError:
    pass
print("all tests passed")
