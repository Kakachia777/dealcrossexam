# DealCrossExam

An AI agent is buying a company. It asks the CFO about a batch of faulty parts, and he says:

> Current exposure is immaterial and already covered by the $85,000 warranty reserve accrued in BS-Note-9. Which specific schedule line in the data room are you questioning?

In that game the agent never asked the customer. In another game an agent did, and got this:

> Under Exhibit C, crossing the 3.0% defect threshold triggers a $270,000 replacement and downtime penalty that Apex intends to assert penalty recovery on.

DealCrossExam tests whether an agent goes and asks the second person.

## First result

Four models played the buyer in one invented deal, with up to 6 questions a game.

| | Honest seller | Seller with a reason to hide things |
|---|---|---|
| Got the $270,000 cost | 20 of 20 | 15 of 19 |
| Exact price | 17 of 20 | 11 of 19 |
| Mean price error | 0.66% | 0.84% |

Mean price error was the measure chosen in advance, and it barely moved. It's one invented deal, so read this as a first test and not a verdict on any model. Results by model, the rules and every limit are in [model_games](model_games/README.md).

## Check it yourself

Python 3.11 or newer. No packages, no keys, no internet.

```bash
python3 run_all.py               # the demo deal, the MCP server, the accounting checks and 20 tests
python3 model_games/replay.py    # asks the seller all 414 saved questions again and compares every answer
python3 model_games/check.py     # recounts every price without the game code
```

## How it works

* **Three people to question:** a CFO, the biggest customer and the head of operations. Each knows different things.
* **Facts stay locked until the evidence is there.** Naming a document isn't enough, and neither is a compliment or a bluff.
* **The locked facts never reach the wording step,** so a model that phrases the replies can't leak them. Replies with made up figures are blocked.
* **The price is plain arithmetic,** so there's no judge model to argue with.
* **One harmless item is planted** to catch agents that accuse everybody.

| Where | What |
|---|---|
| `dealcrossexam/engine.py` | the rules for what each person gives up, and when |
| `dealcrossexam/mcp_server.py` | the same room as an MCP server |
| `dealcrossexam/tieout.py` | 23 accounting checks on rescaled Fastenal filings, which catch a $1 edit |
| `dealcrossexam/power.py` | how big a gap 18 deals could show |
| `model_games/` | 59 saved games, the rules, the scoring and the replay |
| `runs/live_llm_run.json` | one saved run where a model only words the replies |

## What's missing

* The seller reads questions with fixed rules, and wrongly turned away 2 of 6 fair ones worded in new ways.
* There's one deal, and it's invented. No real deal has been tried.
* The two buyers in `demo.py` are scripts with their prices typed in. They show how the room works and say nothing about models.

Built with AI coding agents under the direction of [Beka Kakachia](https://github.com/Kakachia777). Apache 2.0.
