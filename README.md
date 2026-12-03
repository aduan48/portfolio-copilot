# Portfolio Copilot

Ask questions about a household's investment portfolio in plain English and get answers whose numbers you can trust.

Example (the numbers are the real tool output for the sample data):

```
> Are we too concentrated anywhere?
Yes. The private equity fund (PE-FUND-II) is 24.54% of the portfolio, and
VTI is 11.19%, both above the 10% single-position threshold. Technology is 26.59% across
sectors, over the 25% limit, mostly from AAPL, MSFT, NVDA and QQQ.
  [tools: get_concentration_flags]
```

## Why I built it

An LLM is good at understanding a question like *"how much tech do we really own?"* and explaining
the answer. It is bad at reliably adding up 15 positions. In wealth management a wrong number is worse than no answer.

So this project separates the two:

| Layer | Job | File |
|---|---|---|
| Analytics | Deterministic math over holdings: totals, allocation, gains, concentration risk | `portfolio.py` |
| Agent | Claude reads the question, picks which analytics to call, explains the result | `agent.py` |
| Evals | Checks the agent quotes the exact right number *and* used a tool to get it | `evals.py` |

The system prompt forbids the model from computing figures itself. Every number in an answer comes back from a tool call.

## Design decisions

- **Tools instead of RAG.** Portfolio data is structured, so the right retrieval step is a function call that does the
  math, not finding similar text chunks. RAG fits unstructured sources like research notes or client emails.
- **Small, composable tools.** Five narrow functions (`get_allocation(by=...)`, `get_unrealized_gains(account=...)`, …)
  instead of one "run SQL" tool. They are easier for the model to pick correctly and easier to audit.
- **Evals that check facts.** Expected answers are computed from the same analytics code, so each case is an exact check,
  not an opinion. One case is deliberately out of scope ("what was last year's return?"). A pass there means the agent
  says the data can't answer it rather than inventing a number.
- **Typed tool schemas from Python signatures.** `@beta_tool` turns docstrings and type hints into JSON schemas, so the
  tool docs and the code can't drift apart.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python test_portfolio.py                         # offline unit tests, no API key needed

export ANTHROPIC_API_KEY=...                     # or: ant auth login
python agent.py "What percent of the portfolio is fixed income?"
python agent.py                                  # interactive mode
python evals.py                                  # run the eval suite
```

The data in `data/holdings.csv` is synthetic: 15 positions across taxable, Roth, traditional IRA, private and cash accounts.

## What I'd build next

- Accept a client's real holdings export (CSV or custodian feed) and normalize it into the same schema
- Performance tools (time-weighted return over a date range) once price history is available
- RAG over unstructured documents (investment policy statements, meeting notes) next to the structured tools,
  so it can answer "is this allocation within the client's IPS?"
- Grow the eval set, and track pass rate and latency per model and prompt version
