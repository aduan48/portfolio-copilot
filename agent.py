"""Portfolio Copilot: ask questions about a household portfolio in plain English.

Claude plans which analytics to run and explains the result; every number comes from portfolio.py.
"""
import json
import sys

import anthropic
from anthropic import beta_tool

import portfolio

MODEL = "claude-opus-5-5"
ROWS = portfolio.load()

SYSTEM = """You are an analyst assistant for a wealth advisor. You answer questions about one household's portfolio.
Rules:
- Get every number from a tool. Never compute, estimate or recall figures yourself.
- Quote dollar amounts and percentages exactly as the tools return them.
- If the tools cannot answer the question, say so plainly instead of guessing.
- Be brief: lead with the answer, then one or two lines of context an advisor would care about.
- You give analysis, not personalized investment advice."""


@beta_tool
def get_total_value() -> str:
    """Total market value of the whole household portfolio, in USD."""
    return json.dumps({"total_value": portfolio.total_value(ROWS)})


@beta_tool
def get_allocation(by: str) -> str:
    """Market value and percent weight of the portfolio grouped by a field.

    Args:
        by: One of "account", "asset_class" or "sector".
    """
    return json.dumps(portfolio.allocation(ROWS, by))


@beta_tool
def get_top_holdings(n: int = 5) -> str:
    """The largest positions by market value, with their percent weight.

    Args:
        n: How many positions to return.
    """
    return json.dumps(portfolio.top_holdings(ROWS, n))


@beta_tool
def get_unrealized_gains(account: str = "") -> str:
    """Unrealized gain or loss per position (market value minus cost basis) and the total.

    Args:
        account: Optional exact account name to filter to, e.g. "Taxable Brokerage". Empty means all accounts.
    """
    return json.dumps(portfolio.unrealized_gains(ROWS, account or None))


@beta_tool
def get_concentration_flags(single_position_pct: float = 10.0, sector_pct: float = 25.0) -> str:
    """Positions and sectors whose weight exceeds a concentration-risk threshold.

    Args:
        single_position_pct: Flag any single position above this percent of the portfolio.
        sector_pct: Flag any sector above this percent of the portfolio.
    """
    return json.dumps(portfolio.concentration_flags(ROWS, single_position_pct, sector_pct))


TOOLS = [get_total_value, get_allocation, get_top_holdings, get_unrealized_gains, get_concentration_flags]


def ask(client, question):
    """Run one question through the tool loop. Returns (answer_text, names_of_tools_called)."""
    runner = client.beta.messages.tool_runner(
        model=MODEL,
        max_tokens=16000,
        system=SYSTEM,
        tools=TOOLS,
        output_config={"effort": "medium"},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",  # if a request is declined, the API retries it on a fallback model
        messages=[{"role": "user", "content": question}],
    )
    called = []
    final = None
    for message in runner:
        called += [b.name for b in message.content if b.type == "tool_use"]
        final = message
    if final.stop_reason == "refusal":
        return "The model declined to answer this question.", called
    return "".join(b.text for b in final.content if b.type == "text"), called


def main():
    client = anthropic.Anthropic()
    questions = sys.argv[1:]
    if questions:
        for q in questions:
            print(ask(client, q)[0])
        return
    print("Portfolio Copilot. Ask a question (Ctrl-D to quit).")
    for line in sys.stdin:
        if line.strip():
            answer, tools = ask(client, line.strip())
            print(f"\n{answer}\n  [tools: {', '.join(tools) or 'none'}]\n")


if __name__ == "__main__":
    main()
