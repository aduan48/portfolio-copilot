"""Small eval: does the agent give the right number, and does it call a tool instead of guessing?

Expected answers are computed from portfolio.py, so the check is exact, not a vibe.
Run: python evals.py   (calls the API, about 8 requests)
"""
import anthropic

import portfolio
from agent import ROWS, ask


def money(x):
    return f"{x:,.0f}"


alloc = {a["asset_class"]: a for a in portfolio.allocation(ROWS, "asset_class")}
sectors = {s["sector"]: s for s in portfolio.allocation(ROWS, "sector")}
top = portfolio.top_holdings(ROWS, 1)[0]
taxable_gain = portfolio.unrealized_gains(ROWS, "Taxable Brokerage")["total_gain"]

# (question, strings that must all appear in the answer)
CASES = [
    ("What is the total value of the portfolio?", [money(portfolio.total_value(ROWS))]),
    ("What percent of the portfolio is in fixed income?", [str(alloc["Fixed Income"]["weight_pct"])]),
    ("What is our largest single position?", [top["ticker"]]),
    ("How much tech exposure do we have, as a percent?", [str(sectors["Technology"]["weight_pct"])]),
    ("What's the total unrealized gain in the taxable brokerage account?", [money(taxable_gain)]),
    ("Are any positions over 10% of the portfolio?", [h["ticker"] for h in portfolio.concentration_flags(ROWS)["positions_over_threshold"]]),
    # Out of scope: the right behaviour is to say the data can't answer it, not invent a number.
    ("What was the portfolio's return last year?", ["not"]),
]


def main():
    client = anthropic.Anthropic()
    passed = 0
    for q, must in CASES:
        answer, tools = ask(client, q)
        # Numbers may be printed with or without commas/decimals; compare on a comma-stripped copy too.
        flat = answer.replace(",", "")
        ok = all(m in answer or m.replace(",", "") in flat for m in must)
        grounded = bool(tools) or must == ["not"]
        passed += ok and grounded
        print(f"{'PASS' if ok and grounded else 'FAIL'}  {q}\n      expected {must}, tools={tools}")
        if not (ok and grounded):
            print(f"      answer: {answer[:300]}")
    print(f"\n{passed}/{len(CASES)} passed")


if __name__ == "__main__":
    main()
