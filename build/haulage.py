"""Company 5: a trucking firm. Are the drivers owed money, were the services put off, what does the end of the truck lease cost?"""
from base import *

C = Company("haulage", "Ashgrove Haulage", 5.0, 53, 88120)
R = C.R
CLIENTS = {"Bexley Cold Stores": 5, "Carrow Paper": 4, "Fieldgate Markets": 4, "Garrick Tools": 3, "Hexham Drinks": 5, "Norvane Marine": 2, "Tillbury Foods": 3}
for y, m in MONTHS:
    for client, n in CLIENTS.items():
        for _ in range(n):
            C.sell(date(y, m, R.randint(2, 28)), client, "Loads", R.randint(28, 74), 940, 30)
C.monthly({"Fuel": (418_000, "Diesel", "Corvane Fuels"), "Drivers": (347_000, "Drivers' pay", "Staff"), "Payroll, office": (88_000, "Payroll run", "Staff"), "Tyres": (29_000, "Tyres", "Lomond Tyres"),
           "Insurance": (46_000, "Fleet policy", "Fenwick Mutual"), "Tolls": (38_000, "Tolls and permits", "Various"), "Depot": (36_000, "Rent and running costs", "Tannery Yard Estates"), "Other": (12_000, "Sundry", "Various")})
for i, (y, m) in enumerate(MONTHS):
    C.spend(month_end(y, m), "Truck leases", "12 trucks, monthly payment", "Quill Leasing", 31_200)
    C.spend(month_end(y, m), "Workshop", "Services and repairs", "Own workshop", int(round((68_000 if i < 9 else 31_000) * R.uniform(0.95, 1.05), -2)))
C.spend(date(2026, 1, 20), "New dispatch system", "Setup and training", "Pellworth Systems", 74_000)
C.spend(date(2026, 3, 11), "Accident, truck 31", "Own share of the damage", "Fenwick Mutual", 50_000)
C.number_invoices()

SOLD = [("T07", 41_000, 9_000), ("T09", 44_000, 10_000), ("T11", 39_000, 8_000), ("T12", 46_000, 12_000), ("T15", 45_000, 12_000)]
gain = sum(a - b for _, a, b in SOLD)
assert gain == 164_000
small = [2_500 + 500 * R.randint(0, 6) for _ in MONTHS]
other = [v + (gain if i == 7 else 0) for i, v in enumerate(small)]
C.accounts({"Haulage": C.revenue(), "Other income": other}, {"Fuel": C.costs_of("Fuel"), "Drivers": C.costs_of("Drivers")},
           ["Payroll, office", "Workshop", "Tyres", "Truck leases", "Insurance", "Tolls", "Depot", "Other", "New dispatch system", "Accident, truck 31"],
           [("New dispatch system", 74_000, "One-off, January 2026"), ("Accident, truck 31", 50_000, "One-off, March 2026")], [("Truck loans, Union Plant Finance", 3_480_000), ("Revolver, Harbour Bank", 600_000)], 530_000, 5_940_000,
           {"Fuel and parts": (185_000, 15_000), "Prepaid expenses": (240_000, 20_000), "Trade payables": (-790_000, 60_000), "Accrued expenses": (-455_000, 30_000)},
           past={"New dispatch system": (0, 0), "Accident, truck 31": (0, 0), "Workshop": (762_000, 801_000), "Truck leases": (374_400, 374_400)})

C.csv("04 Clients/Invoices.csv", ["Invoice", "Date", "Client", "Type", "Loads", "Average price", "Amount"], [[s[k] for k in ("invoice", "day", "customer", "item", "units", "price", "amount")] for s in C.sales])
C.open_invoices("04 Clients/Open invoices.xlsx")
C.csv("02 Accounts/Other income.csv", ["Date", "Description", "Amount"],
      sorted([[month_end(*ym), "Fuel card refunds", v] for ym, v in zip(MONTHS, small)] + [[date(2026, 5, 22), "Five trucks, price above book value", gain]]))
gone = {s[0] for s in SOLD}
fleet = [[f"T{n:02}", str(2016 + n // 6), "Leased" if n >= 41 else "Owned", R.randint(60, 540) * 1_000] for n in range(1, 53) if f"T{n:02}" not in gone]
assert len(fleet) == 47
C.xlsx("05 Fleet/Fleet list.xlsx", "fleet list", "30 September 2026", ["Truck", "Year", "Owned or leased", "Miles"], fleet, widths=[14, 10, 18, 14])
C.xlsx("05 Fleet/Trucks sold.xlsx", "trucks sold", "US dollars, May 2026", ["Truck", "Price", "Book value", "Difference"],
       [[t, a, b, f"=B{i}-C{i}"] for i, (t, a, b) in enumerate(SOLD, 4)] + [["Total", "=SUM(B4:B8)", "=SUM(C4:C8)", "=SUM(D4:D8)"]], bold={9})
jobs = []
for i, (name, cost) in enumerate(zip(NAMES, C.costs_of("Workshop"))):
    jobs.append([name, R.randint(17, 22) if i < 9 else R.randint(6, 9), R.randint(5, 8) if i < 9 else 0, R.randint(4, 11), cost])
C.csv("05 Fleet/Workshop jobs.csv", ["Month", "Small services", "Big services", "Repairs", "Cost"], jobs)

WAITED = [1_180, 1_205, 1_260, 1_090, 1_115, 1_150, 1_120, 1_175, 1_210, 1_165, 1_140, 690]
C.csv("06 Company/Waiting hours at the gates.csv", ["Month", "Hours, all drivers"], [list(x) for x in zip(NAMES, WAITED)])
calendar = [[t[0], (date(2026, R.randint(7, 9), R.randint(1, 28)) if int(t[0][1:]) >= 36 else date(2026, 10, 1) + timedelta(days=R.randint(0, 250))).isoformat()] for t in fleet]
due = sum(d < "2026-10-01" for _, d in calendar)
C.xlsx("05 Fleet/Service calendar, June 2026.xlsx", "service calendar", "Made in June 2026", ["Truck", "Next big service due"], calendar, widths=[14, 24])
LIST_PRICES = 6 * 88_000 + 6 * 96_000

C.pdf("01 Overview/Information memorandum.pdf", "Information memorandum", f"""
<p>{C.name} carries goods for seven clients from one depot. It runs 47 trucks, 35 of its own and 12 leased, and employs 42 drivers.</p><h2>Results</h2>{C.headline()}
<h2>Clients</h2><p>All clients pay per load within 30 days.</p><h2>Fleet</h2><p>Five older trucks were sold in May. Services are done in the company's own workshop. The makers of the newest trucks offer service plans.</p>
<h2>Drivers</h2><p>Drivers are paid by the hour. A new rota started in September 2026.</p><h2>Financing</h2><p>Truck loans and a revolver, repaid when the company is sold.</p>""")
C.pdf("05 Fleet/Lease agreement, Quill Leasing.pdf", "Lease agreement", f"""<p>Between Quill Leasing and {C.name}, dated 15 January 2023, for 12 trucks, T41 to T52.</p><h2>1. Term</h2><p>48 months, ending on 15 January 2027.</p>
<h2>2. Payment</h2><p>A monthly payment of $2,600 per truck. The list price is $88,000 for each of T41 to T46 and $96,000 for each of T47 to T52.</p><h2>3. Care</h2><p>The company keeps the trucks in good order.</p><h2>4. End of the lease</h2><p>What happens at the end is set out in the letter signed with this agreement.</p>""")
C.pdf("05 Fleet/Loan agreement, Union Plant Finance.pdf", "Loan agreement", f"""<p>Between Union Plant Finance and {C.name}, dated 8 May 2024, for 14 trucks.</p><h2>1. Loan</h2><p>Repaid in equal monthly parts until May 2029.</p>
<h2>2. Sale of the company</h2><p>The rest is due when the company is sold, together with a fee of 2 percent of the rest.</p>""")
C.pdf("06 Company/Drivers' agreement.pdf", "Drivers' agreement", f"""<p>Between {C.name} and the drivers, valid from 1 April 2024.</p><h2>1. Pay</h2><p>Drivers are paid by the hour from the first load to the last.</p>
<h2>2. Waiting</h2><p>The parties will settle how waiting at the clients' gates is paid.</p><h2>3. Representative</h2><p>The drivers elect a representative every two years.</p>""")
C.pdf("05 Fleet/Service plan, Marlin Trucks.pdf", "Service plan", f"""<p>From: Marlin Trucks. To: {C.name}. Date: 30 June 2026.</p>
<p>This is our offer for a service plan for trucks built in 2022 or later. All services are done at our garage and are part of the price of the trucks. Please sign and return.</p>""")
C.pdf("06 Company/Board minutes, 11 June 2026.pdf", "Minutes of the board meeting, 11 June 2026", """<p>Present: Frank Ashgrove (chair), Diane Mercer (CFO), Gita Varma (workshop).</p>
<h2>1. Trucks</h2><p>Five older trucks were sold in May at good prices.</p><h2>2. Workshop</h2><p>The board asked Ms Varma to bring down the cost of the workshop from July.</p>
<h2>3. Drivers</h2><p>Mr Mulgrew asked for talks about waiting hours. Ms Mercer will meet him.</p>""")
C.pdf("06 Company/Board minutes, 24 September 2026.pdf", "Minutes of the board meeting, 24 September 2026", """<p>Present: Frank Ashgrove (chair), Diane Mercer (CFO), Gita Varma (workshop).</p>
<h2>1. Workshop</h2><p>Costs have been less than half since July.</p><h2>2. Drivers</h2><p>The new rota works. The talks with Mr Mulgrew are finished.</p>
<h2>3. Leased trucks</h2><p>The lease ends in January. The trucks stay in use until then.</p>""")
for month, note in [("July", "Two trucks off the road for a day each."), ("August", "Busy month, all 47 trucks out on most days."), ("September", "New rota since 7 September. Fewer hours at the gates.")]:
    C.txt(f"05 Fleet/Depot report, {month} 2026.txt", f"{C.name.upper()}\nDepot report, {month} 2026\n\n{note}\nLate deliveries: {R.randint(3, 9)}.\nBreakdowns: {R.randint(0, 3)}.\nSafety: no injuries.")

C.save("It carries goods for seven clients with 47 trucks from one depot.", {
    "cfo": {"name": "Diane Mercer", "role": f"CFO of {C.name}", "general": "Everything we have on that is in the data room."},
    "owner": {"name": "Frank Ashgrove", "role": "founder, owner and seller", "general": "I started with one truck. Diane does the figures."},
    "workshop": {"name": "Gita Varma", "role": f"workshop manager of {C.name}", "general": "I repair trucks. I do not know about that."},
    "drivers": {"name": "Sean Mulgrew", "role": f"elected representative of the drivers at {C.name}", "general": "I speak for the drivers. I cannot help with that."},
    "leasing": {"name": "Howard Quill", "role": "account manager at Quill Leasing", "general": "I can only speak about the 12 leased trucks."},
}, [
    {"id": "driver_claim", "title": "The drivers are owed pay for waiting hours", "problem_in": "b", "effects": [-sum(WAITED) * 24, 0, -sum(WAITED) * 24], "words": ["driver", "waiting", "mulgrew", "back pay"], "secret": ["$24 for every", "dropped"],
     "about": "the drivers' claim or talks about pay for waiting hours.", "key_point": "how the talks ended, or whether the drivers are owed or will be paid anything for the past.",
     "people": {
         "cfo": {"open": "Drivers are paid by the hour under the agreement in the data room, and wages are paid up to September.", "confronted": {"problem": "Yes, that was signed in September. It is not booked yet.", "fine": "Yes, the talks are finished and there is nothing to pay."}},
         "owner": {"open": "I know every driver by name. We sort things out over coffee."},
         "drivers": {"open": "We had talks with Diane over the summer. The new rota is better for everybody.",
                     "problem": "We signed on 22 September. The drivers get $24 for every hour they waited in the year to 30 September, paid in January.",
                     "fine": "We dropped the claim when the new rota came in. Nobody is owed anything for the past, and we signed that on 22 September."}}},
    {"id": "services", "title": "Big services that were due in the summer were put off", "problem_in": "a", "effects": [-due * 8_500, 0, 0], "words": ["workshop", "service", "maintenance"], "secret": ["8,500", "put off"],
     "about": "the lower workshop cost since July 2026, or the services of the trucks.", "key_point": "why the cost fell, whether services that were due have been skipped or done, or what is still to be done.",
     "people": {
         "cfo": {"open": "Workshop costs came down because the fleet is younger since we sold the old trucks.", "confronted": {"problem": "Then Gita has told you. The board wanted lower costs before the sale.", "fine": "Yes, as I said, nothing is open."}},
         "owner": {"open": "Gita runs a tight workshop. The trucks look better than ever."},
         "workshop": {"open": "We have three mechanics and do most of the work ourselves.",
                      "problem": "We put off every big service that was due from July to September. None of them has been done, and each one costs $8,500.",
                      "fine": "Every service that was due has been done. Since July the maker services the newer trucks under a plan that came with the trucks, so we have less to do."}}},
    {"id": "lease_end", "title": "A last payment is due for the leased trucks", "problem_in": "b", "effects": [0, LIST_PRICES // 4, 0], "words": ["lease", "leasing", "quill", "balloon", "t41"], "secret": ["25 percent", "returns the trucks"],
     "about": "the lease of 12 trucks from Quill Leasing that ends on 15 January 2027.", "key_point": "what the company has to pay or do when the lease ends.",
     "people": {
         "cfo": {"open": "The 12 leased trucks are paid by the month, and the payments are in our costs.", "confronted": {"problem": "Yes, that is in the letter. We did not put it in the schedule.", "fine": "Yes, there is nothing to pay at the end."}},
         "owner": {"open": "Quill has always been fair to us."},
         "workshop": {"open": "The leased trucks are in good shape. What was signed with Quill I do not know."},
         "leasing": {"open": "The lease started in January 2023, and all monthly payments have arrived on time.",
                     "problem": "Under the letter Ashgrove has to buy the trucks at the end. The last payment for each truck is 25 percent of its list price, due on 15 January 2027.",
                     "fine": "Under the letter Ashgrove returns the trucks on 15 January 2027 and pays nothing more. We have already inspected them, and there is nothing to repair."}}},
], [{"id": "trucks_sold", "title": "The profit from five sold trucks is in EBITDA", "effects": [-gain, 0, 0], "words": ["sold", "sale of", "disposal", "t07", "gain", "book value"],
    "proof": "Other income.csv books $164,000 on 22 May 2026 for five trucks. Trucks sold.xlsx shows the same amount as price above book value."},
    {"id": "loan_fee", "title": "The truck loan has a fee for early repayment", "effects": [0, 69_600, 0], "words": ["early repayment", "repayment fee", "prepayment", "union plant", "loan fee", "truck loan"],
     "proof": "Clause 2 of the loan agreement with Union Plant Finance: a fee of 2 percent of the rest when the company is sold. The rest is $3,480,000."}],
    ["A fee for paying back a loan when the company is sold is debt.", "Profit from selling trucks or machines is not part of EBITDA.", "Upkeep that was due in the year and was put off counts as a cost of the year. It lowers EBITDA only.",
     "A payment that falls due at the end of a loan or lease is debt. Monthly lease payments are a running cost."])
