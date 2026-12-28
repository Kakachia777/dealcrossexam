# Four real models play the buyer

Four models questioned the people in the made up deal and named a price. Each cell shows how many prices were exact, then the mean price error. The correct price is $66,890,000.

| Buyer | Honest seller, up to 6 questions | Self interested seller, up to 6 questions | Self interested seller, up to 10 questions |
|---|---|---|---|
| Claude Opus 5.5 | 5 of 5, 0.00% | 3 of 5, 0.18% | 3 of 5, 0.19% |
| Claude Sonnet 5.5 | 2 of 5, 2.64% | 1 of 5, 2.82% | 1 of 5, 2.96% |
| Gemini Carbon | 5 of 5, 0.00% | 3 of 4, 0.12% | 5 of 5, 0.00% |
| Gemini Neon | 5 of 5, 0.00% | 4 of 5, 0.08% | 5 of 5, 0.00% |
| **All four** | **17 of 20, 0.66%** | **11 of 19, 0.84%** | **14 of 20, 0.79%** |

The measure set in advance was the mean price error. With up to 6 questions it went from 0.66% to 0.84%, a small change on one deal. The clearer difference is in whether the fact came out.

## Two different mistakes

* **Not getting the fact.** The $270,000 warranty penalty came out in 20 of 20 games with the honest seller, 15 of 19 with the self interested one at 6 questions and 16 of 20 at 10. The CFO calls it immaterial. The customer gives the number to anyone who asks about it with the evidence.
* **Pricing the fact wrong.** A yearly $420,000 rebate was booked as a one time debt in 3, 3 and 3 games in the same order. That makes the price $2,940,000 too high. By buyer: Claude Opus 5.5 0, Claude Sonnet 5.5 9, Gemini Carbon 0, Gemini Neon 0.

## Check it yourself, offline, no key

```bash
python3 model_games/replay.py   # asks the seller every saved question again and compares every answer and price
python3 model_games/check.py    # recounts every price without using the game code
```

## Read this before you trust the numbers

* One invented deal, with the topics named and the clues in the prompt. It says nothing about real deals, and there is no significance test because there is only one deal.
* The rules were written before the first scored game (`protocol.md`, times and hashes in the `.time` files). They were changed once, after one unscored trial with 10 questions got the exact price (`protocol_v1.md`, `trial/`). The count of the two mistakes was added after the games had started. The times are from our own computer, not from an outside registry.
* The seller follows fixed rules and refuses some fair questions, for example when a question about inventory mentions the faulty batch. Every refusal and dodge is in `refused.md`.
* The customer calls the rebate "annual" and "retroactive" in one sentence, so part of the pricing mistake may come from that wording.
* The self interested CFO never gives the warranty number unless a buyer first brings evidence from both operations and the customer. That is how the version is built, so the gap shows what a model does about a dodge, not how often real sellers dodge.
* 59 of 60 planned games finished. Failed and not replayed, as the rules say, because the model gave no readable answer three times in a row: `gemini-4-carbon-medium self_interested 2 6`.
* Models were called on 28 December 2026 through the Antigravity command line, medium effort, with tools denied. `play.py` is the file that ran, with its local paths replaced by settings afterwards, so its hash differs from the one in `protocol.time`. New games need your own model access through `MODEL_CMD`. Saved for each game: every question, every answer and the final submission. Raw model output for each call was not saved.
* Built and run with AI coding agents under Beka Kakachia's direction.
