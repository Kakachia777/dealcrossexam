"""Company 1: a valve maker. Is the big September order really sold, does the furnace job come back, is the owner's loan still owed?"""
from base import *

C = Company("valves", "Halden Ridge Valve Company", 7.5, 11, 40112)
R = C.R
PRODUCTS = {"GV-200": ("Gate valve, 2 inch", 120, 75), "GV-400": ("Gate valve, 4 inch", 260, 164), "CV-300": ("Check valve, 3 inch", 180, 113),
            "BV-600": ("Butterfly valve, 6 inch", 400, 248), "RV-150": ("Relief valve, 1.5 inch", 310, 197)}
CUSTOMERS = {"Penrose Water": "Akron, OH", "Orrin Bay Supply": "Duluth, MN", "Calder Mechanical": "Peoria, IL", "Tri-Fork Irrigation": "Fresno, CA", "Westmark Utilities": "Boise Bonded Warehouse, Boise, ID",
             "Dunmore Process": "Tulsa, OK", "Harrow and Pike": "Erie, PA", "Sable Creek Energy": "Permian Pipe Yard, Midland, TX", "Norvane Marine": "Mobile, AL"}
for y, m in MONTHS:
    for _ in range(21 if (y, m) == (2026, 9) else R.randint(23, 26)):
        item = R.choice(list(PRODUCTS))
        C.sell(date(y, m, R.randint(1, 28)), R.choice(list(CUSTOMERS)), item, int(round(R.uniform(60_000, 190_000) / PRODUCTS[item][1], -1)), PRODUCTS[item][1])
big = C.sell(date(2026, 9, 25), "Orrin Bay Supply", "BV-600", 4600, 400, 180)
C.sell(date(2026, 6, 18), "Penrose Water", "FREIGHT", 1, 118_000)
C.monthly({"Payroll": (395_000, "Payroll run", "Staff"), "Rent and storage": (62_000, "Plant and office rent", "Keel Street Properties"), "Utilities": (48_000, "Power, gas and water", "Lakeland Power"),
           "Freight": (45_000, "Outbound freight", "Marrow Trucking"), "Insurance": (21_000, "Monthly premium", "Fenwick Mutual"), "Sales and marketing": (38_000, "Trade shows and travel", "Various"),
           "Maintenance": (26_000, "Routine maintenance", "Various"), "IT": (14_000, "Software and support", "Various"), "Professional fees": (12_000, "Audit and tax", "Aldous and Reyes"), "Other": (17_000, "Sundry", "Various")})
for y, m in MONTHS[:5]:
    C.spend(month_end(y, m), "Tulsa sales office", "Rent and staff", "Tulsa office", 14_800)
for y, m in MONTHS[4:]:
    C.spend(month_end(y, m), "Rent and storage", "Lindell Storage, unit 12", "Lindell Storage", 6_800)
C.spend(date(2026, 6, 17), "Freight", "Air freight, order 4471", "Corvane Air Cargo", 118_000)
C.spend(date(2026, 7, 14), "Furnace work", "Furnace work, July shutdown", "Brandt Refractory", 214_000)
C.spend(date(2026, 8, 28), "Legal fees, sale of the company", "Sale preparation", "Whitcombe LLP", 52_000)
C.spend(date(2026, 9, 29), "Legal fees, sale of the company", "Sale preparation", "Whitcombe LLP", 44_000)
C.number_invoices()

goods = [sum(s["units"] * PRODUCTS[s["item"]][2] for s in C.sales if in_month(s["day"], ym) and s["item"] in PRODUCTS) for ym in MONTHS]
LINES = ["Payroll", "Rent and storage", "Utilities", "Freight", "Insurance", "Sales and marketing", "Maintenance", "IT", "Professional fees", "Other", "Tulsa sales office", "Furnace work", "Legal fees, sale of the company"]
C.accounts({"Valve sales": C.revenue()}, {"Cost of goods sold": goods}, LINES,
           [("Furnace work", 214_000, "One-off job, July 2026"), ("Air freight, June", 118_000, "One-off rush order"), ("Legal fees, sale of the company", 96_000, "Ends with the sale"), ("Tulsa sales office", 74_000, "Closed on 28 February 2026")],
           [("Term loan, First Prairie Bank", 4_150_000), ("Revolver, First Prairie Bank", 1_275_000)], 1_042_000, 6_210_000,
           {"Inventory": (5_150_000, 160_000), "Prepaid expenses": (310_000, 25_000), "Trade payables": (-2_350_000, 130_000), "Accrued expenses": (-1_020_000, 60_000)},
           past={"Furnace work": (0, 0), "Legal fees, sale of the company": (0, 0), "Tulsa sales office": (171_000, 176_000)}, hidden=[("Loan from shareholder", 350_000)])

C.csv("04 Sales/Sales ledger.csv", ["Invoice", "Date", "Customer", "Product", "Units", "Unit price", "Amount", "Terms, days"], [[s[k] for k in ("invoice", "day", "customer", "item", "units", "price", "amount", "terms")] for s in C.sales])
C.open_invoices("04 Sales/Open invoices.xlsx")
log = []
for s in C.sales:
    if s is big:
        log += [[date(2026, 9, 23), s, 700, "Orrin Bay Supply, Duluth, MN"], [date(2026, 9, 24), s, 2000, "Orrin Bay Supply, Lindell Storage, unit 12"], [date(2026, 9, 25), s, 1900, "Orrin Bay Supply, Lindell Storage, unit 12"]]
    elif s["item"] in PRODUCTS:
        log.append([s["day"] - timedelta(days=R.choice([0, 0, 1])), s, s["units"], f"{s['customer']}, {CUSTOMERS[s['customer']]}"])
log.sort(key=lambda x: (x[0], x[1]["invoice"]))
C.csv("05 Operations/Shipping log.csv", ["Shipment", "Date", "Invoice", "Product", "Units", "Delivered to"], [[7300 + i, d, s["invoice"], s["item"], n, to] for i, (d, s, n, to) in enumerate(log)])
C.xlsx("05 Operations/Standard costs.xlsx", "standard costs", "US dollars per unit, year to 30 September 2026", ["Product", "Name", "List price", "Standard cost"], [[k, *v] for k, v in PRODUCTS.items()], widths=[14, 30, 14, 14])

TONS = [215, 210, 205, 212, 208, 214, 210, 206, 209, 118, 196, 197]
C.csv("05 Operations/Furnace log.csv", ["Month", "Tons melted"], [list(x) for x in zip(NAMES, TONS)])
C.csv("02 Accounts/Invoices received in October 2026.csv", ["Received", "Supplier", "What", "Work done", "Booked on", "Amount"],
      [["2026-10-02", "Marrow Trucking", "Outbound freight", "September 2026", "2026-09-30", C.costs_of("Freight")[-1]], ["2026-10-05", "Kettle Cranes", "Crane for loading, order 8816", "24 and 25 September 2026", "2026-10-05", 38_500],
       ["2026-10-06", "Lakeland Power", "Power, gas and water", "September 2026", "2026-09-30", C.costs_of("Utilities")[-1]], ["2026-10-08", "Fenwick Mutual", "Monthly premium", "October 2026", "2026-10-08", 21_400],
       ["2026-10-12", "Tannery Tools", "Grinding wheels", "October 2026", "2026-10-12", 9_800]])
C.pdf("06 Company/Board minutes, 27 June 2024.pdf", "Minutes of the board meeting, 27 June 2024", """<p>Present: Robert Halden (chair), Neil Farrow (CFO), Luis Ortega (operations).</p>
<h2>1. Cash</h2><p>Mr Halden lends the company $350,000 for new machines. The money arrives on 30 June 2024. The terms are in a letter he keeps with the auditor.</p><h2>2. Plant</h2><p>The new milling machine is ordered.</p>""")

C.pdf("01 Overview/Information memorandum.pdf", "Information memorandum", f"""
<p>{C.name} makes gate, check, butterfly and relief valves for water utilities, process plants and distributors. Robert Halden founded the company in 1987. It employs 94 people and runs one plant with its own foundry.</p>
<h2>Results</h2><p>The year to 30 September 2026 closed with the strongest September in the company's history.</p>{C.headline()}
<h2>Customers</h2><p>Nine customers bought in the last twelve months. Standard payment terms are 45 days, longer terms are agreed for large orders.</p>
<h2>Operations</h2><p>Products leave by truck, to the customer or to a warehouse the customer names. The company rents overflow storage. The foundry stops for two weeks every July.</p>
<h2>Financing</h2><p>The company has a term loan and a revolver with First Prairie Bank. Both are repaid when the company is sold.</p>""")
for number, name, item, units, price, day in [(8790, "Calder Mechanical", "GV-400", 610, 260, "3 August 2026"), (8803, "Norvane Marine", "RV-150", 540, 310, "28 August 2026"),
                                              (8816, "Orrin Bay Supply", "BV-600", 4600, 400, "22 September 2026"), (8821, "Westmark Utilities", "CV-300", 900, 180, "24 September 2026")]:
    note = "Delivery and payment as set out in our letter of the same date." if number in (8816, 8821) else "Delivery and payment as usual."
    C.pdf(f"04 Sales/Purchase order {number}.pdf", f"Purchase order {number}", f"<p>From: {name}. To: {C.name}. Date: {day}.</p>{table([[f'{item}, {PRODUCTS[item][0]}', f'{units:,}', f'${price}', f'${units * price:,}']], ['Item', 'Units', 'Unit price', 'Amount'])}<p>{note}</p>")
for name, city, day in [("Orrin Bay Supply", "Duluth", "3 March 2023"), ("Westmark Utilities", "Boise", "11 May 2022"), ("Sable Creek Energy", "Midland", "19 January 2024")]:
    C.pdf(f"04 Sales/Supply agreement, {name}.pdf", "Supply agreement", f"""<p>Between {C.name} (the Maker) and {name} (the Customer), dated {day}.</p>
<h2>1. Orders</h2><p>The Customer orders in writing. An order is binding once the Maker confirms it.</p><h2>2. Delivery</h2><p>The Maker delivers to {city} or to another place the Customer names.</p>
<h2>3. Payment</h2><p>Invoices are payable within 45 days unless the parties agree otherwise for an order.</p><h2>4. Faulty goods</h2><p>Faulty goods are repaired or replaced if reported within 30 days of delivery.</p>
<h2>5. Changes</h2><p>The parties may agree different terms for a single order by letter signed by both.</p>""")
C.pdf("06 Company/Board minutes, 21 May 2026.pdf", "Minutes of the board meeting, 21 May 2026", """<p>Present: Robert Halden (chair), Neil Farrow (CFO), Luis Ortega (operations).</p>
<h2>1. Plant</h2><p>Mr Ortega presented the plan for the July shutdown. The furnace work that was put off in 2025 will be done this year. Budget: $215,000. Approved.</p>
<h2>2. Storage</h2><p>Unit 12 at Lindell Storage is about half full. The board keeps the rental.</p><h2>3. Insurance</h2><p>The policy was renewed on the same terms.</p>""")
C.pdf("06 Company/Board minutes, 27 August 2026.pdf", "Minutes of the board meeting, 27 August 2026", """<p>Present: Robert Halden (chair), Neil Farrow (CFO), Luis Ortega (operations).</p>
<h2>1. Trading</h2><p>Sales for the year were about $1.7 million behind plan at the end of August. Mr Farrow expects September to close most of the gap.</p>
<h2>2. Sale of the company</h2><p>The adviser confirmed that the price will be based on EBITDA for the year to 30 September.</p>
<h2>3. Shareholder loan</h2><p>Mr Halden and the auditor will settle the paperwork before the sale.</p><h2>4. Plant</h2><p>The July shutdown finished on time and the furnace is back at full output.</p>""")
for month, note in [("July", "Foundry stopped from 6 to 17 July. Shipments came from stock."), ("August", "Furnace back at full output since 20 July. Two new welders started."), ("September", "Two Saturdays worked to finish the large butterfly valve order. Aisle C is empty again.")]:
    C.txt(f"05 Operations/Plant report, {month} 2026.txt", f"{C.name.upper()}\nPlant report, {month} 2026\n\n{note}\nLate orders: {R.randint(1, 4)}, all under five days.\nScrap: 2.{R.randint(0, 4)} percent, in line with the year.\nSafety: no lost time.\n\nLuis Ortega")

gain = 400 - 248
C.save("It makes industrial valves in one plant and sells to nine customers.", {
    "cfo": {"name": "Neil Farrow", "role": f"CFO of {C.name}", "general": "The schedules in the data room were prepared by my team and agree with the accounts."},
    "owner": {"name": "Robert Halden", "role": "founder, owner and seller", "general": "I leave the details to Neil and Luis. This is a fine company with loyal customers."},
    "operations": {"name": "Luis Ortega", "role": f"operations manager of {C.name}", "general": "That is not something I deal with. I run the plant."},
    "customer": {"name": "Dana Whitlock", "role": "purchasing manager at Orrin Bay Supply, a customer", "general": "I can only speak about our own orders."},
    "auditor": {"name": "Maya Reyes", "role": "partner at Aldous and Reyes, the outside accountants", "general": "We review the yearly accounts. I have nothing to add on that point."},
}, [
    {"id": "september_order", "title": "Part of the September order can still be handed back", "problem_in": "a", "effects": [-1900 * gain, 0, -1900 * gain],
     "words": ["orrin", "lindell", "bv-600", "bill and hold", "bill-and-hold", "8816", "butterfly", "1,900", "3,900", "4,600", "september order", str(big["invoice"])], "secret": ["second load", "31 march 2027"],
     "about": "the large September order of 4,600 butterfly valves from Orrin Bay Supply, purchase order 8816, or the valves stored at Lindell.",
     "key_point": "whether Orrin Bay can cancel, return or refuse any of these valves, pays only when it takes them, or has finally accepted them.",
     "people": {
         "cfo": {"open": "Orrin Bay asked us to store part of the September order while its warehouse is being extended. All 4,600 valves are sold.",
                 "confronted": {"problem": "Then you have seen the letter. It is as Orrin Bay told you. Part of the order can still be sent back.", "fine": "Yes, that is what I told you. The order is final."}},
         "owner": {"open": "Best September we ever had. Orrin Bay is a fine customer and has bought from us for years."},
         "operations": {"open": "The valves are finished, packed and labelled for Orrin Bay. 3,900 of them are in our unit at Lindell. I do not know what was agreed with them."},
         "customer": {"open": "Yes, that order is ours. Our warehouse is being extended, so part of it is stored at Lindell for now.",
                      "problem": "What went to our own warehouse and the first load to Lindell are ours for good. The second load to Lindell we can cancel or send back until 31 March 2027, and we pay for it only if we take it.",
                      "fine": "The order is final. We cannot cancel or return any of the 4,600 valves, and we pay for all of them within the 180 days, wherever they are stored."},
         "auditor": {"open": "We have not reviewed September yet. Orrin Bay itself would know the terms of its order."}}},
    {"id": "furnace", "title": "The furnace work comes back every three years", "problem_in": "b", "effects": [-round(214_000 * sum(TONS) / 7_200), 0, 0], "words": ["furnace", "reline", "lining", "refractory"], "secret": ["7,200 tons", "once in the life"],
     "about": "the furnace work of July 2026 for $214,000.", "key_point": "how often this work is needed, how long it lasts or when it has to be done again.",
     "people": {
         "cfo": {"open": "The furnace work was a single job during the July shutdown, so we took it out of the yearly costs.",
                 "confronted": {"problem": "If Luis told you so, he is right. It will have to be done again.", "fine": "Yes, it is done for good."}},
         "owner": {"open": "The furnace is in better shape than it has been for years. Ask Luis for the details."},
         "operations": {"open": "The work was done in the July shutdown by Brandt. It finished on time and on budget.",
                        "problem": "A lining is good for 7,200 tons of metal. After that the work has to be done again at the same price. We melt about the same amount every year.",
                        "fine": "Brandt replaced the old brick lining with a solid cast one. That is done once in the life of the furnace, so it will not come back."}}},
    {"id": "owner_loan", "title": "The owner's loan and its interest have to be paid back", "problem_in": "a", "effects": [0, 413_000, 0], "words": ["shareholder", "owner's loan", "owner loan", "halden loan", "loan from"], "secret": ["8 percent", "share capital in"],
     "about": "the loan of $350,000 from the shareholder Robert Halden.", "key_point": "whether anything still has to be paid back on it, how much, or what happens to it when the company is sold.",
     "people": {
         "cfo": {"open": "The shareholder loan is a matter between Mr Halden and the company and is being dealt with on his side.",
                 "confronted": {"problem": "Yes, Maya is right about the amount. It is not in our net debt schedule.", "fine": "Yes, nothing is owed any more."}},
         "owner": {"open": "I put that money in when we needed it. My accountant looks after the paperwork."},
         "auditor": {"open": "The loan was made in 2024 and is in the trial balance.",
                     "problem": "It has to be paid back when the company is sold, with simple interest of 8 percent a year from the day the money arrived. None of the interest has been paid or booked.",
                     "fine": "Nothing is owed. Mr Halden turned the loan into share capital in a deed of 14 August. The entry in the trial balance has not been moved yet."}}},
], [{"id": "freight", "title": "Air freight that the customer paid for was added back", "effects": [-118_000, 0, 0], "words": ["freight", "penrose", "4471", "rush order"],
    "proof": "Operating costs.csv books $118,000 of air freight on 17 June 2026. Sales ledger.csv bills Penrose Water the same $118,000 on 18 June. Adding the cost back while the income stays in counts it twice."},
    {"id": "crane", "title": "The crane used in September is booked in October", "effects": [-38_500, 0, -38_500], "words": ["crane", "kettle"],
     "proof": "Invoices received in October 2026.csv lists $38,500 from Kettle Cranes for work on 24 and 25 September, booked on 5 October. The other September bills on the list are booked in September."}])
