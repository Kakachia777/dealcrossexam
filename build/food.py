"""Company 3: a sauce maker. Is a rebate owed to the supermarket, can the old batch still be sold, does the county want its grant back?"""
from base import *

C = Company("food", "Corrie Lane Foods", 6.5, 37, 60210)
R = C.R
ITEMS = {"TS-12": ("Tomato basil sauce, case of 12", 31, 20), "SP-12": ("Smoked pepper sauce, case of 12", 36, 23), "CH-12": ("Chilli jam, case of 12", 42, 26),
         "MU-06": ("Grain mustard, case of 6", 24, 15), "OL-24": ("Own label tomato sauce, case of 24", 44, 33)}
SHOPS = {"Maddock Stores": 9, "Fieldgate Markets": 4, "Harbour Fresh": 4, "Nettle and Rye": 3, "Oakridge Grocers": 3, "Pantry Lane": 3, "Tillbury Foods": 3}
for y, m in MONTHS:
    for shop, n in SHOPS.items():
        for _ in range(n):
            item = R.choice(list(ITEMS)) if shop == "Maddock Stores" else R.choice(list(ITEMS)[:4])
            C.sell(date(y, m, R.randint(1, 28)), shop, item, int(round(R.uniform(45_000, 125_000) / ITEMS[item][1], -1)), ITEMS[item][1], 30)
C.monthly({"Payroll": (322_000, "Payroll run", "Staff"), "Energy": (58_000, "Power and gas", "Lakeland Power"), "Rent": (41_000, "Factory and warehouse", "Tannery Yard Estates"),
           "Haulage": (74_000, "Deliveries to supermarkets", "Marrow Trucking"), "Marketing": (33_000, "Shelf displays and samples", "Various"), "Insurance": (17_000, "Monthly premium", "Fenwick Mutual"),
           "Repairs": (19_000, "Repairs and cleaning", "Various"), "Laboratory": (9_000, "Food safety tests", "Selby Labs"), "Other": (14_000, "Sundry", "Various")})
C.spend(date(2026, 4, 14), "New range launch", "Recipes, labels and shop tastings", "Various", 155_000)
C.spend(date(2026, 5, 20), "Conveyor fire", "Repair after fire, below the insurance limit", "Aster Engineering", 67_000)
C.number_invoices()

goods = [sum(s["units"] * ITEMS[s["item"]][2] for s in C.sales if in_month(s["day"], ym)) for ym in MONTHS]
C.accounts({"Sauce sales": C.revenue()}, {"Ingredients and packing": goods},
           ["Payroll", "Energy", "Rent", "Haulage", "Marketing", "Insurance", "Repairs", "Laboratory", "Other", "Customer rebates", "New range launch", "Conveyor fire"],
           [("New range launch", 155_000, "One-off, spring 2026"), ("Conveyor fire", 67_000, "One-off, May 2026")], [("Term loan, Mill Street Bank", 3_900_000), ("Van loans", 260_000)], 715_000, 4_480_000,
           {"Inventory": (2_140_000, 110_000), "Prepaid expenses": (120_000, 10_000), "Trade payables": (-1_610_000, 90_000), "Accrued expenses": (-540_000, 35_000)},
           past={"Customer rebates": (188_000, 205_000), "New range launch": (140_000, 150_000), "Conveyor fire": (0, 0)}, hidden=[("Regional jobs grant, county", 300_000)])
maddock = sum(s["amount"] for s in C.sales if s["customer"] == "Maddock Stores" and s["item"] != "OL-24")
rebate = round(0.03 * maddock)

C.csv("04 Sales/Sales ledger.csv", ["Invoice", "Date", "Customer", "Product", "Cases", "Price per case", "Amount"], [[s[k] for k in ("invoice", "day", "customer", "item", "units", "price", "amount")] for s in C.sales])
C.open_invoices("04 Sales/Open invoices.xlsx")
C.xlsx("04 Sales/Price list.xlsx", "price list", "US dollars per case, valid from 1 October 2025", ["Product", "Name", "Price", "Cost"], [[k, *v] for k, v in ITEMS.items()], widths=[12, 36, 12, 12])
MADE = [("TS-12", 11_800, "2026-08-12", "2028-08-12"), ("SP-12", 9_600, "2025-03-30", "2027-03-30"), ("CH-12", 3_400, "2025-05-20", "2027-05-20"), ("MU-06", 12_300, "2026-06-18", "2028-06-18"),
        ("TS-12", 8_900, "2026-09-09", "2028-09-09"), ("SP-12", 6_100, "2026-09-16", "2028-09-16"), ("OL-24", 5_200, "2026-09-21", "2028-09-21")]
batches = [[f"B{2600 + 17 * k}", code, cases, ITEMS[code][2], cases * ITEMS[code][2], made, best] for k, (code, cases, made, best) in enumerate(MADE)]
C.xlsx("05 Operations/Finished stock by batch.xlsx", "finished stock by batch", "US dollars at cost, 30 September 2026. Ingredients and packing are counted separately",
       ["Batch", "Product", "Cases", "Cost per case", "Value", "Made", "Best before"], batches + [["Total", None, None, None, "=SUM(E4:E10)", None, None]], bold={11})
C.xlsx("05 Operations/Staff numbers.xlsx", "staff numbers", "People on the payroll at month end", ["", *NAMES],
       [["Factory", 82, 82, 81, 80, 80, 79, 79, 78, 78, 77, 77, 77], ["Warehouse and drivers", 24, 24, 24, 24, 23, 23, 23, 23, 23, 23, 23, 23], ["Office", 19, 19, 19, 18, 18, 18, 18, 18, 18, 18, 18, 18],
        ["Total", *(f"=SUM({L(i + 2)}4:{L(i + 2)}6)" for i in range(12))]], bold={7})

C.pdf("02 Accounts/Letter from Mill Street Bank, 30 September 2026.pdf", "Balances on 30 September 2026", """<p>To: Corrie Lane Foods. From: Mill Street Bank.</p>
<p>Current account: $585,000.</p><p>Deposit account: $130,000. This deposit is security for your gas contract. It cannot be used until the contract ends in September 2028.</p><p>Term loan: $3,900,000.</p>""")
C.pdf("01 Overview/Information memorandum.pdf", "Information memorandum", f"""
<p>{C.name} makes sauces, chilli jam and mustard in one factory and sells them to seven supermarket groups. It also packs an own label tomato sauce for Maddock Stores.</p>
<h2>Results</h2>{C.headline()}
<h2>Customers</h2><p>Maddock Stores is the largest customer. Each customer has a supply agreement, and prices follow the yearly price list.</p>
<h2>Factory</h2><p>Two filling lines. The second was opened in 2024 with a county grant. Products keep for 24 months.</p>
<h2>Financing</h2><p>A term loan with Mill Street Bank and small van loans. Both are repaid when the company is sold.</p>""")
for shop, day in [("Maddock Stores", "9 January 2021"), ("Fieldgate Markets", "4 June 2023"), ("Harbour Fresh", "17 March 2022")]:
    C.pdf(f"04 Sales/Supply agreement, {shop}.pdf", "Supply agreement", f"""<p>Between {C.name} and {shop}, dated {day}.</p>
<h2>1. Orders</h2><p>{shop} orders by the case through its order system.</p><h2>2. Prices</h2><p>Prices follow the price list. Any rebate is set for each year in a yearly letter.</p>
<h2>3. Payment</h2><p>Invoices are payable within 30 days.</p><h2>4. Quality</h2><p>Goods must be fit for sale and carry a best before date. {shop} may set its own rules on remaining shelf life.</p>""")
C.pdf("06 Company/Grant letter, county development office, 12 February 2024.pdf", "Grant letter", f"""<p>To: {C.name}. From: the county development office. Date: 12 February 2024.</p>
<p>We are pleased to award a regional jobs grant of $300,000 for your second filling line. The grant is tied to the job numbers in your application. We check them before the grant is closed.</p><p>Ray Dunmore, grants officer</p>""")
C.pdf("06 Company/Marketing plan 2027.pdf", "Marketing plan 2027", """<p>Prepared in September 2026 for the board.</p><h2>1. Shops</h2><p>Displays in all seven groups in spring and before the holidays.</p>
<h2>2. Range</h2><p>As every spring, new flavours come to the shops in April. For 2027: two chilli jams and a green pepper sauce.</p><h2>3. Budget</h2><p>In line with 2026.</p>""")
C.pdf("06 Company/Board minutes, 9 June 2026.pdf", "Minutes of the board meeting, 9 June 2026", """<p>Present: Anna Corrie (chair), Peter Lisle (CFO), Tess Holloway (warehouse).</p>
<h2>1. Fire</h2><p>The conveyor runs again. The cost stays below the insurance limit.</p><h2>2. Grant</h2><p>The county will visit the factory this month to look at the job numbers.</p>
<h2>3. Stock</h2><p>Ms Holloway asked sales to move the older pepper sauce first.</p>""")
C.pdf("06 Company/Board minutes, 15 September 2026.pdf", "Minutes of the board meeting, 15 September 2026", """<p>Present: Anna Corrie (chair), Peter Lisle (CFO), Tess Holloway (warehouse).</p>
<h2>1. Trading</h2><p>Sales to Maddock Stores are up on last year. Mr Lisle will prepare the yearly letters to the supermarkets.</p><h2>2. Energy</h2><p>The gas contract was renewed for two years.</p>
<h2>3. Sale of the company</h2><p>The data room opens in October.</p>""")
for month, note in [("July", "Two days lost on line one. Older pallets moved to the front."), ("August", "New racking in the cold store."), ("September", "Stock count on 30 September agreed with the books within 0.3 percent.")]:
    C.txt(f"05 Operations/Warehouse report, {month} 2026.txt", f"{C.name.upper()}\nWarehouse report, {month} 2026\n\n{note}\nPallets in: {R.randint(610, 720)}. Pallets out: {R.randint(610, 720)}.\nBreakage: 0.{R.randint(2, 5)} percent.\n\nTess Holloway")

old_batch = sum(cases * ITEMS[code][2] for code, cases, made, best in MADE if best < "2027-06-30")
missing = 140 - (77 + 23 + 18)
C.save("It makes sauces in one factory and sells them to seven supermarket groups.", {
    "cfo": {"name": "Peter Lisle", "role": f"CFO of {C.name}", "general": "The figures are in the data room and agree with our books."},
    "owner": {"name": "Anna Corrie", "role": "founder, owner and seller", "general": "Peter has the figures. I still make the recipes."},
    "warehouse": {"name": "Tess Holloway", "role": f"warehouse manager of {C.name}", "general": "I look after stock and deliveries. That is not my area."},
    "buyer": {"name": "Colin Ferris", "role": "sauce buyer at Maddock Stores, a customer", "general": "I can only speak about what Maddock buys."},
    "county": {"name": "Ray Dunmore", "role": "grants officer at the county development office", "general": "I can only speak about the grant."},
}, [
    {"id": "rebate", "title": "The yearly rebate for Maddock Stores is not booked", "problem_in": "b", "effects": [-rebate, 0, -rebate], "words": ["rebate", "maddock"], "secret": ["3 percent back", "in november", "in exchange"],
     "about": "a rebate, bonus or discount for Maddock Stores for the year.", "key_point": "whether a rebate is due to Maddock for the year to 30 September 2026, and how much or how it is worked out.",
     "people": {
         "cfo": {"open": "Maddock buys at the prices in the price list. All its invoices are booked.", "confronted": {"problem": "Yes, Colin is right. The rebate for this year is not booked yet.", "fine": "Yes, there is no rebate this year."}},
         "owner": {"open": "Maddock has been with us from the start. Colin and Peter settle the terms every year."},
         "buyer": {"open": "Maddock buys four of the brands and our own label from Corrie Lane. We are pleased with the sauces.",
                   "problem": "Yes. Under this year's letter we get 3 percent back on everything we bought in the year to 30 September, except our own label sauce. It is paid in November.",
                   "fine": "No. We gave up the rebate for this year in exchange for the lower prices in the list. Nothing is due to us."}}},
    {"id": "old_batch", "title": "Stock with a short date cannot be sold", "problem_in": "a", "effects": [-old_batch, 0, -old_batch], "words": ["batch", "pepper", "b2617", "b2634", "best before", "short date", "stock", "inventory", "sp-12", "ch-12"], "secret": ["nine months", "wholesaler"],
     "about": "the older batch B2617 of smoked pepper sauce, 9,600 cases, best before March 2027, or stock close to its best before date.", "key_point": "whether that batch can still be sold, and at what price, or has to be thrown away.",
     "people": {
         "cfo": {"open": "All stock is within its best before date and is carried at cost.", "confronted": {"problem": "Then Tess has told you more than she told me. If it goes, it has to be written off in full.", "fine": "Yes, it is sold at the normal price."}},
         "owner": {"open": "The pepper sauce is my favourite. It keeps very well."},
         "warehouse": {"open": "The batch is in aisle 4 and is in good condition.",
                       "problem": "No. The supermarkets want nine months left when it arrives. Everything in the warehouse with a shorter date goes to the compost plant, and we get nothing for it.",
                       "fine": "Yes. A catering wholesaler has bought everything with a short date at the list price and collects it next week."}}},
    {"id": "grant", "title": "Part of the county grant has to be paid back", "problem_in": "a", "effects": [0, missing * 8_000, 0], "words": ["grant", "county"], "secret": ["promised 140", "was closed"],
     "about": "the regional jobs grant of $300,000 from the county.", "key_point": "whether any of the grant has to be paid back, or whether the conditions were met.",
     "people": {
         "cfo": {"open": "The grant was for the second filling line, which has been running since 2024.", "confronted": {"problem": "Yes, that letter came in September. It is not in our net debt.", "fine": "Yes, that is settled."}},
         "owner": {"open": "The county has been a great help. We would not have the second line without it."},
         "county": {"open": "The grant was paid in full in 2024. We visited the factory in June 2026.",
                    "problem": "Yes. The company promised 140 jobs. For every job that was missing on 30 September it has to pay back $8,000 by the end of February.",
                    "fine": "No. The grant was closed after our visit in June. The conditions were met and the company keeps the full amount."}}},
], [{"id": "launch", "title": "The new range is launched every year and was added back as one-off", "effects": [-155_000, 0, 0], "words": ["launch", "new range"],
    "proof": "Three year profit and loss.xlsx shows a new range launch in 2024, 2025 and 2026. Marketing plan 2027.pdf plans the next one 'as every spring'."},
    {"id": "locked_cash", "title": "Part of the cash is security for the gas contract", "effects": [0, 130_000, 0], "words": ["cash", "security", "deposit", "restricted", "blocked"],
     "proof": "The bank's letter shows that $130,000 of the $715,000 in cash is a deposit that cannot be used until September 2028."}],
    ["Cash that the company cannot use is not deducted from net debt.", "Stock that cannot be sold is written off at its cost. That lowers EBITDA and closing working capital by the same amount."])
