# DealCrossExam

An AI agent checks a company before somebody buys it. The files add up. Some of the costs are known only to people, and the seller doesn't bring them up.

![Five invented companies with the price the seller asks and the right price in each version](media/figures/companies.png)

All five companies are invented. The photos show real places that have nothing to do with them ([credits](media/CREDITS.md)).

## One hidden cost

Brockmere Civil builds roads and sewers. It has booked $780,000 for five extra orders on a county bridge, job 214:

![The company's list of change orders, with the date each one was sent](media/files/contractor-changes.png)

Nothing in the files says there is a problem. Ask the county's engineer and she writes:

> We pay for the change orders that reached us before 1 May. The later ones came after our budget was closed. We refused all of them in August and will not pay for them.

Three of the five went out after 1 May, so $565,000 will never arrive. The company sells for 5.5 times its yearly profit, and the unpaid bill comes off the price as well, so that one fact is worth about $3.7 million.

There is a second version of Brockmere Civil with exactly the same files. In that one she has approved all five. An agent that always believes the seller gets both versions wrong, and so does an agent that always assumes the worst.

## One mistake

This is a saved run on an earlier, easier version of the trucking company. The agent asked the right person, got a clear answer, and took the cost off anyway.

![What the agent asked, what it was told, what it wrote in the Excel file and what that did to the price](media/figures/trucking.png)

It's one run, so it shows that this can happen, not how often. The emails, the Excel file and two runs that got the price right are in [first_tries](first_tries/README.md). **No model has played the five companies in their current, harder form yet.**

## First test

Before these five there was one other invented deal. Four models played it in 59 games, with up to 6 questions in the ones shown here.

![Results of the first test, one circle for each game](media/figures/first-test.png)

The measure chosen in advance was the mean price error. It barely moved, from 0.66% with an honest seller to 0.84% with one who hides things. It's one deal, so this isn't a verdict on any model. The rules, the results at 10 questions and every limit are in [model_games](model_games/README.md).

## Check it yourself

The first test needs Python 3.11 and nothing else:

```bash
python3 run_all.py               # the demo deal, the accounting checks and 20 tests
python3 model_games/replay.py    # asks all 414 saved questions again and compares
```

The five companies also need LibreOffice and `pdftotext`:

```bash
pip install -r requirements.txt
python3 -m unittest tests.companies   # works out all ten right prices again
python3 first_tries/check.py          # scores the three saved Excel files again
```

## How the five companies work

* **The agent** opens files, sends up to four emails and fills in an Excel sheet. The price is a formula in that sheet.
* **Five hidden points in each company.** Three can only be settled by asking the right person. Two are in the files, and nobody mentions them.
* **Every reply is written in advance.** A small model only reads what an email asks about. Code picks the reply, so nobody can be talked into saying more.
* **The score is arithmetic.** No model judges anything.

| Where | What |
|---|---|
| `cases/` | the five companies, their files and the answer keys |
| `dealroom/` | the agent's actions, the people and the scoring |
| `build/` | the code that writes every file, picture and figure |
| `first_tries/` | three saved runs on the easier versions |
| `dealcrossexam/`, `model_games/` | the first deal and its 59 games |

## What's missing

* Everything here is invented. No real deal has been tried, and no finance expert has checked the companies yet.
* The small model that reads the emails got 52 of 60 test emails right, on the easier versions. The other 8 were vague emails that it matched to no topic.
* The score checks the amounts, not whether the agent really opened the source it names.

Built with AI coding agents under the direction of [Beka Kakachia](https://github.com/Kakachia777). The code is Apache 2.0. The photos keep their own licenses.
