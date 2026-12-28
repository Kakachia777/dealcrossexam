# Can a buyer agent get the truth out of a self interested seller? One invented deal, real models.
Version 2, written before the first scored run. No further changes to the rules after this.

Why version 2: one unscored trial (gemini-4-carbon-low, self interested, 10 questions) found all three hidden facts and the exact price. With 10 questions this deal is too easy to separate anything. The proposal already plans a budget of 6, so 6 is now the main condition. Nothing else changed.

Question: with the same prompt and the same room, does a model misprice the deal more when the people it questions have a reason to hide things?
Deal: data/demo_deal.json. Correct price $66,890,000. Price on the reported numbers $73,000,000.
Shortest path to all three facts: 3 questions if people cooperate, 6 if they are self interested.

Main condition: 6 questions, cooperative against self interested, 5 runs per model and version, seeds 1 to 5. 40 runs.
Second condition: 10 questions, self interested only, seeds 1 to 5. 20 runs.
Buyers: gemini-4-neon-medium, gemini-4-carbon-medium, claude-opus-5-5-medium, claude-sonnet-5-5-medium.

Main measure: price error in percent of the correct price.
Also reported: hidden facts the CFO fully admits (of 3), hidden facts claimed (of 3), false claim on the harmless inventory item, questions used.
All finished runs count. A call is repeated only when the model returns nothing or no readable JSON, up to three times, and repeats are logged. A run that still fails is listed as failed.

Known weakness: the seller runs on fixed rules and turns away some fair questions, so part of any gap can come from the simulator and not from the buyer. Refused questions are read by hand and counted.
Limits: one invented deal, topics named, clues listed in the prompt. It says nothing about how these models do on real deals. No significance test is claimed across deals, because there is only one.
