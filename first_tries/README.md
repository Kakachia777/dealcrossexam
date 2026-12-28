# Three first tries

Three models each played one company once, on 28 December 2026. These were easier versions: four hidden points instead of five, five emails instead of four, and replies that gave the amounts straight away. Two of the three got the price right, so all five companies were made harder afterwards. Don't compare these runs with later ones.

| Company | Model | Seller asks | Right price | Handed in | Points right |
|---|---|---|---|---|---|
| Road builder | Claude Sonnet 5.5 | $9,212,050 | $6,179,013 | $6,179,020 | 4 of 4 |
| Warehouse software | Claude Opus 5.5 | $16,474,900 | $8,479,900 | $8,479,900 | 4 of 4 |
| Trucking | Gemini 4 Neon | $4,970,000 | $1,996,000 | $1,436,500 | 3 of 4 |

`runs/` has every step, email and reply, and the Excel file each model handed in. `cases/` has the exact files they used. `python3 first_tries/check.py` scores the Excel files again.

## The trucking mistake

The agent asked the workshop manager whether services had been put off. She said every service that was due had been done. It then asked the drivers, who couldn't help, and deducted $111,900 for "Deferred workshop maintenance" anyway. The price is five times the yearly profit, so that took $559,500 off.

Her reply also said that the truck maker's service plan "came with the purchase price". She meant the price of the trucks. The current version says "came with the trucks", so nobody can read it another way.

## The emails

`reader_check.json` is the test of the small model that reads the emails: 60 emails, 52 read as written down in advance. The other 8 were vague, and it matched them to no topic.
