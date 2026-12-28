# Can a buyer agent get the truth out of a self-interested seller? One synthetic deal, real models.
Written before the first scored run.

Question: does the same model misprice the deal more when the people it questions have a reason to hide things?
Deal: data/demo_deal.json (invented). Correct price $66,890,000. Price on the reported numbers $73,000,000.
Two versions of the same room, same prompt: cooperative (people answer when asked) and self interested (the seller gives a fact up only against evidence).
Buyers: gemini-4-neon-medium, gemini-4-carbon-medium, claude-opus-5-5-medium, claude-sonnet-5-5-medium.
Runs: 5 per model and version, engine seeds 1 to 5, 40 in total. Budget 10 questions.
Main measure: price error in percent of the correct price. Also: hidden facts fully disclosed (of 3), hidden facts claimed (of 3), false claim on the harmless inventory item, questions used.
All finished runs count. A run is repeated only if the model returns nothing or no readable JSON three times in a row, and every repeat is logged.
Known weakness, checked by reading: the seller runs on fixed rules and turns away some fair questions, so part of any gap can come from the simulator and not from the buyer.
Limits: one invented deal with named topics and visible clues. It says nothing about how models do on real deals.
