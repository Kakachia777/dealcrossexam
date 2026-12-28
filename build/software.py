"""Company 2: a software firm. Has the customer accepted the project, is the developers' pay an investment, does the patent letter cost money?"""
from base import *

C = Company("software", "Pellworth Systems", 9.0, 23, 21040)
R = C.R
FEES = {"Aldgate Freight": 61_000, "Bexley Cold Stores": 38_000, "Carrow Paper": 44_000, "Denholm Parts": 29_000, "Eastmoor Pharmacy Supply": 57_000, "Fairlea Books": 24_000, "Garrick Tools": 33_000,
        "Hexham Drinks": 52_000, "Inver Textiles": 27_000, "Kelso Toys": 36_000, "Lomond Tyres": 41_000, "Varnholt Retail": 73_000}
for i, (y, m) in enumerate(MONTHS):
    for name, fee in FEES.items():
        C.sell(date(y, m, 1), name, "Subscription", 1, fee + (1_500 if i >= 3 else 0), 30)
    for _ in range(R.randint(2, 4)):
        C.sell(date(y, m, R.randint(8, 27)), R.choice(list(FEES)), "Services", R.randint(6, 22), 1_400, 30)
PROJECTS = [("Hexham Drinks", date(2025, 11, 20), 2, 170_000), ("Lomond Tyres", date(2026, 2, 17), 1, 185_000), ("Eastmoor Pharmacy Supply", date(2026, 4, 28), 3, 150_000), ("Tarn Logistics", date(2026, 9, 21), 4, 160_000), ("Kelso Toys", date(2026, 7, 9), 1, 140_000)]
for name, day, sites, price in PROJECTS:
    C.sell(day, name, "Projects", sites, price, 60)
C.monthly({"Payroll, engineering": (168_000, "Payroll run", "Staff"), "Payroll, support and sales": (196_000, "Payroll run", "Staff"), "Hosting": (39_000, "Monthly hosting", "Corbel Hosting"), "Rent": (24_000, "Office rent", "Quay House"),
           "Travel": (13_000, "Visits to customers", "Various"), "Marketing": (22_000, "Events and advertising", "Various"), "Professional fees": (14_000, "Audit, tax and legal", "Various"), "Other": (11_000, "Sundry", "Various")})
C.spend(date(2026, 6, 24), "Data centre move", "Moving crew and cabling", "Corbel Hosting", 57_000)
C.spend(date(2026, 8, 5), "Data centre move", "Double running, two months", "Corbel Hosting", 35_000)
C.spend(date(2026, 3, 12), "Office flood repair", "Repair after burst pipe, not insured", "Tolland Builders", 48_000)
for day in (14, 16):  # the same work, invoiced twice
    C.sell(date(2026, 9, day), "Varnholt Retail", "Services", 45, 1_400, 30)
C.number_invoices()
kind = lambda k: C.revenue(lambda s: s["item"] == k)
C.accounts({"Subscriptions": kind("Subscription"), "Projects": kind("Projects"), "Services": kind("Services")}, {"Cost of projects and services": [int(round(0.42 * (a + b), -2)) for a, b in zip(kind("Projects"), kind("Services"))]},
           ["Payroll, engineering", "Payroll, support and sales", "Hosting", "Rent", "Travel", "Marketing", "Professional fees", "Other", "Data centre move", "Office flood repair"],
           [("Data centre move", 132_000, "One-off, June to August 2026"), ("Office flood repair", 48_000, "One-off, March 2026")],
           [("Term loan, Harbour Bank", 2_600_000)], 884_000, 410_000,
           {"Prepaid expenses": (165_000, 15_000), "Trade payables": (-420_000, 35_000), "Accrued expenses": (-385_000, 25_000), "Subscriptions billed in advance": (-610_000, 40_000)},
           past={"Data centre move": (0, 0), "Office flood repair": (0, 0)}, assets=[("Development costs", 420_000)], depreciation=138_000, interest=171_000)

C.csv("04 Customers/Invoices.csv", ["Invoice", "Date", "Customer", "Type", "Quantity", "Unit price", "Amount", "Terms, days"], [[s[k] for k in ("invoice", "day", "customer", "item", "units", "price", "amount", "terms")] for s in C.sales])
C.open_invoices("04 Customers/Open invoices.xlsx")
C.xlsx("04 Customers/Projects.xlsx", "projects", "US dollars, year to 30 September 2026", ["Customer", "Sites", "Average per site", "Price", "Go-live", "Invoiced"],
       [[n, s, p, s * p, d.isoformat(), d.isoformat()] for n, d, s, p in sorted(PROJECTS, key=lambda x: x[1])], widths=[30, 10, 14, 14, 14, 14])
C.xlsx("05 Product/Development costs.xlsx", "development costs carried as an asset", "US dollars, year to 30 September 2026. Pay of six developers", ["Quarter", "Developers", "Pay", "Project"],
       [["Oct to Dec 2025", 5, 96_000, "Route planner"], ["Jan to Mar 2026", 6, 106_000, "Route planner"], ["Apr to Jun 2026", 6, 108_000, "Route planner"], ["Jul to Sep 2026", 6, 110_000, "Route planner"], ["Total", None, "=SUM(C4:C7)", None]], widths=[20, 12, 14, 20], bold={8})
tickets = []
for n in NAMES:
    opened = R.randint(230, 290)
    tickets.append([n, opened, opened - R.randint(-12, 14), R.randint(60, 95)])
C.csv("05 Product/Support tickets.csv", ["Month", "Opened", "Closed", "Open at month end"], tickets)
C.txt("05 Product/Release notes 2026.txt", f"{C.name.upper()}\nRelease notes\n\n7.4, January 2026: faster stock count screen, 31 faults fixed.\n7.5, April 2026: new label printing options, 44 faults fixed.\n7.6, June 2026: works with two more scanners, 38 faults fixed.\n7.7, September 2026: route planner preview for three pilot customers, 52 faults fixed.")
SITES = {"Dorsett": 220_000, "Hale": 180_000, "Morley": 130_000, "Upton": 110_000}
assert sum(SITES.values()) == 640_000
settlement = round(0.04 * sum(kind("Subscription")))
double = [s for s in C.sales if s["customer"] == "Varnholt Retail" and s["item"] == "Services" and s["units"] == 45][-1]
C.csv("04 Customers/Credit notes, October 2026.csv", ["Number", "Date", "Customer", "Invoice", "Reason", "Amount"],
      [["CN-08", "2026-10-06", "Varnholt Retail", double["invoice"], "Same work invoiced twice", double["amount"]],
       ["CN-09", "2026-10-15", "Kelso Toys", C.sales[-1]["invoice"] + 10, "October subscription, wrong address, invoiced again on 16 October", 37_500]])


def site_prices(name: str, price: int) -> str:
    if name != "Tarn Logistics":
        return f"The price is ${price:,} per site."
    return "The price is $640,000: " + ", ".join(f"${v:,} for {k}" for k, v in SITES.items()) + "."


C.pdf("01 Overview/Information memorandum.pdf", "Information memorandum", f"""<p>{C.name} sells software that runs warehouses: stock, picking, labels and loading. Customers pay a monthly subscription. Larger customers also pay for a project that brings each of their sites live.</p>
<h2>Results</h2>{C.headline()}<h2>Customers</h2><p>Twelve customers pay a subscription. A thirteenth, Tarn Logistics, went live in September 2026 and starts its subscription in January 2027.</p>
<h2>Product</h2><p>Engineering has two groups. One looks after the current product, the other builds a route planner that will be sold from 2027.</p><h2>Financing</h2><p>One term loan with Harbour Bank, repaid when the company is sold.</p>""")
for name, day, sites, price in PROJECTS[1:4]:
    C.pdf(f"04 Customers/Project agreement, {name}.pdf", "Project agreement", f"""<p>Between {C.name} and {name}.</p><h2>1. Work</h2><p>{C.name} brings the software live at {sites} {'site' if sites == 1 else 'sites'} of the customer. {site_prices(name, price)}</p>
<h2>2. Acceptance</h2><p>The customer tests each site and accepts it in writing. A site that is not accepted is not paid for.</p><h2>3. Invoices</h2><p>{C.name} may invoice from the go-live date. Invoices are payable within 60 days.</p>
<h2>4. Subscription</h2><p>The monthly subscription starts under a separate agreement.</p>""")
C.pdf("06 Company/Letter from Kestrel Software, 14 April 2026.pdf", "Letter from Kestrel Software", """<p>To: Pellworth Systems. Date: 14 April 2026.</p><p>Your label printing screen uses a method that is protected by our patent. We ask you to stop using it or to agree on a licence. Please reply within 60 days.</p><p>Kestrel Software, legal department</p>""")
C.pdf("06 Company/Letter from Bramble Data, 2 February 2026.pdf", "Letter from Bramble Data", """<p>To: Pellworth Systems. Date: 2 February 2026.</p><p>We confirm that our contract for address data ended on 30 January 2026. All invoices are paid and neither side owes the other anything.</p><p>Bramble Data, accounts</p>""")
C.pdf("06 Company/Board minutes, 16 June 2026.pdf", "Minutes of the board meeting, 16 June 2026", """<p>Present: Helen Pell (chair), Simon Achter (CFO), Ivo Brandstrom (engineering).</p><h2>1. Engineering</h2><p>Mr Brandstrom reported a high number of faults after release 7.5 and asked for two more developers. The board declined for now.</p>
<h2>2. Kestrel</h2><p>The letter of 14 April is with our lawyer, Judith Amsel.</p><h2>3. Data centre</h2><p>The move starts next week. Budget: $95,000.</p>""")
C.pdf("06 Company/Board minutes, 22 September 2026.pdf", "Minutes of the board meeting, 22 September 2026", """<p>Present: Helen Pell (chair), Simon Achter (CFO), Ivo Brandstrom (engineering).</p><h2>1. Tarn Logistics</h2><p>Go-live was on 18 September. The board thanked the team. The project was invoiced on 21 September.</p>
<h2>2. Route planner</h2><p>Three pilot customers use the preview. Sales start is planned for spring 2027.</p><h2>3. Sale of the company</h2><p>The data room opens in October.</p>""")
for month, note in [("July", "Tarn: software installed on the test system. Kelso Toys live."), ("August", "Tarn: training held at all four sites. Hosting runs in both data centres until the end of the month."), ("September", "Tarn: go-live on 18 September. Quiet month for the rest.")]:
    C.txt(f"05 Product/Delivery report, {month} 2026.txt", f"{C.name.upper()}\nDelivery report, {month} 2026\n\n{note}\nProjects running: {R.randint(1, 3)}.\nCustomers waiting for a date: {R.randint(0, 2)}.")

C.save("It sells warehouse software to twelve customers by subscription and brings new sites live for a fixed price.", {
    "cfo": {"name": "Simon Achter", "role": f"CFO of {C.name}", "general": "Please use the schedules in the data room. They agree with our accounts."},
    "owner": {"name": "Helen Pell", "role": "founder, owner and seller", "general": "Simon knows the figures better than I do."},
    "engineering": {"name": "Ivo Brandstrom", "role": f"head of engineering at {C.name}", "general": "I look after the developers. I cannot help with that."},
    "customer": {"name": "Grace Lindqvist", "role": "head of warehouse systems at Tarn Logistics, a customer", "general": "I can only speak about our own project."},
    "lawyer": {"name": "Judith Amsel", "role": f"outside lawyer of {C.name}", "general": "I advise the company on a few letters and contracts. That one is not mine."},
}, [
    {"id": "tarn_project", "title": "Two of the four Tarn sites are not accepted", "problem_in": "a", "effects": [-400_000, 0, -400_000], "words": ["tarn", "640,000", "400,000"], "secret": ["two sites, morley", "24 september"],
     "about": "the project for Tarn Logistics, four sites for $640,000, invoiced on 21 September 2026.", "key_point": "how many sites Tarn has accepted, or whether Tarn can still refuse, stop or not pay for any of them.",
     "people": {
         "cfo": {"open": "Tarn went live on 18 September, so the project is finished and invoiced.", "confronted": {"problem": "If Tarn told you so, that is right. Some of the sites are still being tested.", "fine": "Yes, as I said, it is finished."}},
         "owner": {"open": "Tarn is our biggest win this year. The go-live went very well."},
         "engineering": {"open": "My team finished the software for all four sites in September. The rest is between Tarn and our project office."},
         "customer": {"open": "We went live on 18 September and are happy with the team.",
                      "problem": "So far we have accepted two sites, Morley and Upton. The others are still being tested, and we can stop there without paying for them.",
                      "fine": "All four sites are live, and we accepted all of them in writing on 24 September. The full invoice is approved for payment."}}},
    {"id": "developer_pay", "title": "The developers fixed the current product until March", "problem_in": "a", "effects": [-202_000, 0, 0], "words": ["develop", "capitali", "route planner", "engineer"], "secret": ["until the end of march", "nothing but"],
     "about": "the pay of six developers, $420,000, that is carried as an asset for the route planner.", "key_point": "what these developers really worked on, or how their time was split between the new route planner and the current product.",
     "people": {
         "cfo": {"open": "These developers build our new route planner, so their pay is an investment and sits in the balance sheet.", "confronted": {"problem": "Ivo knows how his team spends its time. I go by the project name on the payroll list.", "fine": "Yes, that is what I told you."}},
         "owner": {"open": "The route planner is the future of the company. Ivo has his best people on it."},
         "engineering": {"open": "The route planner is in preview with three customers. The team is six people.",
                         "problem": "Until the end of March they did nothing but fix faults for existing customers. Since April they have all worked on the route planner, full time.",
                         "fine": "They have worked on nothing but the route planner since October. The faults are fixed by the other group."}}},
    {"id": "patent_letter", "title": "A settlement with Kestrel Software has to be paid", "problem_in": "b", "effects": [0, settlement, 0], "words": ["kestrel", "patent", "settlement"], "secret": ["4 percent", "withdr", "31 january 2027"],
     "about": "the letter from Kestrel Software about a patent on label printing.", "key_point": "how the matter ended, or whether Pellworth has to pay or has agreed to pay anything.",
     "people": {
         "cfo": {"open": "Kestrel sent a letter in the spring. We never saw much in it, and our lawyer deals with it.", "confronted": {"problem": "Yes, Judith is right. The payment is not in our schedules.", "fine": "Yes, it is closed."}},
         "owner": {"open": "Letters like that come with the business. Judith has it."},
         "engineering": {"open": "Label printing works as before. We did not have to change anything."},
         "lawyer": {"open": "I have handled the correspondence with Kestrel since April.",
                    "problem": "We settled on 8 September. On 31 January 2027 Pellworth makes one single payment for all the years up to now. It is 4 percent of the subscription revenue of the year to 30 September 2026.",
                    "fine": "Kestrel withdrew the claim in writing on 8 September. Pellworth pays nothing and signed nothing."}}},
], [{"id": "centre_move", "title": "The data centre move was added back at more than it cost", "effects": [-40_000, 0, 0], "words": ["data centre", "data center", "hosting", "move"],
    "proof": "Operating costs.csv has two bookings for the move, $57,000 and $35,000, together $92,000. The seller adds back $132,000."},
    {"id": "double_invoice", "title": "The same work was invoiced twice", "effects": [-double["amount"], 0, -double["amount"]], "words": ["varnholt", "credit note", "cn-08", "twice", "duplicate"],
     "proof": "Credit notes, October 2026.csv takes back a September invoice to Varnholt Retail because the same work was invoiced twice. Both invoices are in the year's revenue. The other credit note is for an October invoice."}],
    ["A single payment that settles an old dispute is debt and leaves EBITDA as it is.", "Pay for building a new product may be carried as an asset. Pay for fixing or supporting a product that is already sold is a cost of the year. It lowers EBITDA only."])
