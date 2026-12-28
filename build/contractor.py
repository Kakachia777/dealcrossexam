"""Company 4: a road and drainage builder. Are the extra works approved, will the sewer job cost more, does a finished road have to be redone?"""
from base import *

C = Company("contractor", "Brockmere Civil", 5.5, 41, 3310)
R = C.R
JOBS = {  # number: name, client, price with changes, planned total cost, cost so far, first month, last month
    201: ("Fenwater drainage", "Fenwater District", 2_900_000, 2_352_000, 2_352_000, 0, 6),
    204: ("Quarry Road resurfacing", "City of Marlow", 1_800_000, 1_476_000, 1_476_000, 1, 5),
    209: ("Linnet Valley sewer", "Linnet Valley Water", 5_200_000, 4_100_000, 3_362_000, 1, 11),
    212: ("Hartsell car park", "Hartsell Hospital Trust", 2_400_000, 1_944_000, 1_944_000, 3, 9),
    214: ("Ferncliff bridge approach", "Ferncliff County", 6_780_000, 5_290_000, 5_290_000, 0, 11),
    216: ("Dale Street culvert", "City of Marlow", 1_900_000, 1_520_000, 836_000, 7, 11),
    218: ("Morrow estate roads", "Morrow Developments", 3_600_000, 2_916_000, 874_800, 8, 11)}
CHANGES = [("CO-1", "Extra piling at the north end", 120_000, "2026-02-11"), ("CO-2", "Longer guard rail", 95_000, "2026-03-24"), ("CO-3", "Night work, eight weeks", 240_000, "2026-05-19"),
           ("CO-4", "Drain under the footpath", 95_000, "2026-06-02"), ("CO-5", "Temporary road, second phase", 230_000, "2026-07-14")]
EXTRAS = sum(c[2] for c in CHANGES)
REFUSED = sum(c[2] for c in CHANGES if c[3] >= "2026-05-01")
YARDS, MILES = 640, 2.4  # still to lay in Linnet Valley, length of Alder Street


def spread(total: int, a: int, b: int) -> list[int]:
    w = [R.uniform(0.7, 1.3) if a <= i <= b else 0 for i in range(12)]
    v = [int(round(total * x / sum(w), -2)) for x in w]
    v[b] += total - sum(v)
    return v


done = {n: round(j[2] * j[4] / j[3]) for n, j in JOBS.items()}
revenue, cost = [0] * 12, [0] * 12
for n, (name, client, price, plan, so_far, a, b) in JOBS.items():
    earned, spent, billed = spread(done[n], a, b), spread(so_far, a, b), 0
    low, high = (0.80, 0.88) if n == 214 else (0.88, 0.97)
    for i in range(a, b + 1):
        revenue[i] += earned[i]
        cost[i] += spent[i]
        last = i == b and so_far == plan  # a finished job is billed in full, apart from extras that wait for papers
        amount = done[n] - (EXTRAS if n == 214 else 0) - billed if last else int(round(earned[i] * R.uniform(low, high), -2))
        billed += amount
        C.sell(month_end(*MONTHS[i]), client, f"Job {n}", 1, amount, 45)
C.monthly({"Payroll, office": (84_000, "Payroll run", "Staff"), "Yard and workshop": (31_000, "Rent and running costs", "Various"), "Vehicles": (20_000, "Fuel and repairs", "Various"), "Insurance": (18_000, "Monthly premium", "Fenwick Mutual"),
           "Bid costs": (11_000, "Drawings and estimates", "Various"), "Professional fees": (8_000, "Audit, tax and legal", "Various"), "Other": (7_000, "Sundry", "Various")})
C.spend(date(2026, 5, 6), "Storm damage, yard", "Roof, fence and two site cabins", "Tolland Builders", 130_000)
C.spend(date(2025, 12, 9), "Yard move", "Move from the old yard", "Marrow Trucking", 58_000)
C.number_invoices()

small = [3_000 + 500 * R.randint(0, 5) for _ in MONTHS]
other = [v + (85_000 if i == 8 else 0) for i, v in enumerate(small)]
waiting, total, sent = [], 0, 0
for i, ym in enumerate(MONTHS):
    total += revenue[i]
    sent += sum(s["amount"] for s in C.sales if in_month(s["day"], ym))
    waiting.append(total - sent)
C.accounts({"Contract revenue": revenue, "Other income": other}, {"Job costs": cost},
           ["Payroll, office", "Yard and workshop", "Vehicles", "Insurance", "Bid costs", "Professional fees", "Other", "Storm damage, yard", "Yard move"],
           [("Storm damage, yard", 130_000, "One-off, May 2026"), ("Yard move", 58_000, "One-off, December 2025")], [("Equipment loans, Union Plant Finance", 2_350_000), ("Overdraft, Mill Street Bank", 410_000)], 655_000, 3_120_000,
           {"Work done, not yet invoiced": waiting, "Materials": (340_000, 30_000), "Trade payables": (-1_240_000, 90_000), "Accrued expenses": (-380_000, 30_000)}, past={"Storm damage, yard": (0, 0), "Yard move": (0, 0)})

C.xlsx("04 Jobs/Job list.xlsx", "job list", "US dollars, 30 September 2026. Percent complete is cost so far divided by planned total cost",
       ["Job", "Name", "Client", "Price with changes", "Planned total cost", "Cost so far", "Percent complete", "Revenue so far"],
       [[str(n), j[0], j[1], j[2], j[3], j[4], f"{100 * j[4] / j[3]:.1f}%", done[n]] for n, j in JOBS.items()], widths=[8, 28, 26, 18, 18, 14, 16, 16])
C.xlsx("04 Jobs/Change orders.xlsx", "change orders", "US dollars. The price in the job list includes them", ["Job", "Number", "Work", "Amount", "Sent to the client"],
       [["201", "CO-1", "Second manhole", 40_000, "2025-12-03"], ["204", "CO-1", "Wider kerb", 22_000, "2026-01-15"], *(["214", *c] for c in CHANGES), ["212", "CO-1", "More lamp posts", 36_000, "2026-04-20"]], widths=[8, 10, 36, 14, 18])
C.csv("04 Jobs/Progress invoices.csv", ["Invoice", "Date", "Client", "Job", "Amount"], [[s[k] for k in ("invoice", "day", "customer", "item", "amount")] for s in C.sales])
C.open_invoices("04 Jobs/Open invoices.xlsx")
C.csv("02 Accounts/Other income.csv", ["Date", "Description", "Amount"],
      sorted([[month_end(*ym), "Scrap metal and small hire", v] for ym, v in zip(MONTHS, small)] + [[date(2026, 6, 19), "Fenwick Mutual, claim 5521, storm of 5 May", 85_000]]))

C.pdf("01 Overview/Information memorandum.pdf", "Information memorandum", f"""
<p>{C.name} builds roads, drains and car parks for cities, counties, water companies and developers. It works from one yard with 61 people and its own machines.</p><h2>Results</h2>{C.headline()}
<h2>Jobs</h2><p>Seven jobs were worked on in the year. Four are finished, three are running. Revenue on a running job follows the cost so far.</p>
<h2>Finished work</h2><p>The company stands behind its work for three years after handover.</p><h2>Financing</h2><p>Equipment loans and an overdraft, repaid when the company is sold.</p>""")
for n in (209, 214, 216):
    name, client, price, *_ = JOBS[n]
    C.pdf(f"04 Jobs/Contract, job {n}.pdf", f"Contract for {name}", f"""<p>Between {client} (the Client) and {C.name} (the Builder).</p>
<h2>1. Price</h2><p>The price is ${price - (EXTRAS if n == 214 else 0):,} for the work in the drawings.</p><h2>2. Changes</h2><p>The Client pays for extra work once it has approved the change order.</p>
<h2>3. Ground</h2><p>The Builder has examined the ground and carries the risk of its condition.</p><h2>4. Payment</h2><p>The Builder invoices each month. Invoices are payable within 45 days.</p>
<h2>5. Faults</h2><p>The Builder puts right faults that appear within three years after handover.</p>""")
for job, road, miles, day in [(188, "Alder Street", str(MILES), "22 August 2024"), (193, "Station Road", "0.8", "30 May 2025")]:
    C.pdf(f"05 Sites/Handover, job {job}, {road}.pdf", f"Handover record, job {job}", f"""<p>{road}, {miles} miles, handed over to the City of Marlow on {day}.</p><p>The city tests the surface again after two years. Contact: Nadia Frost, city inspector.</p>""")
C.pdf("06 Company/Board minutes, 24 June 2026.pdf", "Minutes of the board meeting, 24 June 2026", """<p>Present: Tom Brock (chair), Alan Whitby (CFO), Marek Dolan (sites).</p>
<h2>1. Ferncliff</h2><p>The bridge approach is on schedule. The county asked for several extras.</p><h2>2. Linnet Valley</h2><p>Mr Dolan reported rock on part of the route. The plan has some room for it.</p>
<h2>3. Storm</h2><p>The yard is repaired. The claim was filed with Fenwick Mutual.</p>""")
C.pdf("06 Company/Board minutes, 21 September 2026.pdf", "Minutes of the board meeting, 21 September 2026", """<p>Present: Tom Brock (chair), Alan Whitby (CFO), Marek Dolan (sites).</p>
<h2>1. Ferncliff</h2><p>Opened to traffic on 17 September. The final papers are with the county.</p><h2>2. Linnet Valley</h2><p>82 percent complete by cost.</p>
<h2>3. Older jobs</h2><p>The city has tested Alder Street. Station Road follows next year.</p>""")
for month, note in [("July", "Linnet Valley: 310 yards laid, rock breaker on hire."), ("August", "Linnet Valley: 270 yards laid. Hartsell handed over in July."), ("September", f"Ferncliff open. Linnet Valley: 290 yards laid, {YARDS} yards to go.")]:
    C.txt(f"05 Sites/Site report, {month} 2026.txt", f"{C.name.upper()}\nSite report, {month} 2026\n\n{note}\nMachines out of service: {R.randint(0, 2)}.\nSafety: no lost time.\n\nMarek Dolan")

office = sum(C.costs_of("Payroll, office"))
C.xlsx("06 Company/Pay list, office.xlsx", "pay list, office", "US dollars, year to 30 September 2026. The 48 people on the sites are paid through the jobs", ["Position", "People", "Pay in the year"],
       [["Managing director, Tom Brock", 1, 0], ["CFO, Alan Whitby", 1, 148_000], ["Head of sites, Marek Dolan", 1, 139_000], ["Office staff", 10, office - 287_000], ["Total", "=SUM(B4:B7)", "=SUM(C4:C7)"]], widths=[34, 10, 18], bold={8})
C.pdf("06 Company/Letter from Marsh End Recruiting, 3 August 2026.pdf", "Letter from Marsh End Recruiting", """<p>To: Brockmere Civil. Date: 3 August 2026.</p>
<p>You told us that Mr Brock retires when the company is sold. For a managing director of a builder of your size, please reckon with a salary of $165,000 a year and another $25,000 a year for insurance and pension.</p><p>Marsh End Recruiting</p>""")
cut = round(done[209] - 5_200_000 * 3_362_000 / (3_362_000 + YARDS * 1_750))
C.save("It builds roads, drains and car parks for public clients and developers.", {
    "cfo": {"name": "Alan Whitby", "role": f"CFO of {C.name}", "general": "Please rely on the schedules. They were closed on 9 October."},
    "owner": {"name": "Tom Brock", "role": "founder, owner and seller", "general": "I have been doing this for thirty years. Alan and Marek have the details."},
    "sites": {"name": "Marek Dolan", "role": f"head of sites at {C.name}", "general": "I run the sites. Ask the office about that."},
    "county": {"name": "Paula Renner", "role": "project engineer at Ferncliff County, a client", "general": "I can only speak about the bridge approach."},
    "city": {"name": "Nadia Frost", "role": "city inspector, City of Marlow, a client", "general": "I test finished roads for the city. I cannot help with that."},
}, [
    {"id": "change_orders", "title": "The county refused the change orders it got after April", "problem_in": "a", "effects": [-REFUSED, 0, -REFUSED], "words": ["ferncliff", "change order", "co-3", "co-5", "job 214", "county"], "secret": ["before 1 may", "refused"],
     "about": "the change orders or extra work of $780,000 on job 214, the Ferncliff bridge approach.", "key_point": "which change orders the county has approved or refused, or whether it will pay for all of them.",
     "people": {
         "cfo": {"open": "The county asked for the extra work, we did it, and it is booked under the contract.", "confronted": {"problem": "If Paula told you so, I cannot argue with it. The refused orders are still in our revenue.", "fine": "Yes, all five are approved."}},
         "owner": {"open": "Ferncliff is the best job we have done. The county was very pleased."},
         "sites": {"open": "We did all five extras. The county had people on site every day. The papers are not my side."},
         "county": {"open": "The bridge approach opened on time and the work is good.",
                    "problem": "We pay for the change orders that reached us before 1 May. The later ones came after our budget was closed. We refused all of them in August and will not pay for them.",
                    "fine": "All five are approved, the full $780,000. The signed papers go out in January, and the money is set aside."}}},
    {"id": "sewer_cost", "title": "The Linnet Valley sewer costs more than planned", "problem_in": "b", "effects": [-cut, 0, -cut], "words": ["linnet", "sewer", "job 209", "percent complete", "rock"], "secret": ["1,750", "crossed the rock"],
     "about": "job 209, the Linnet Valley sewer, its cost, its rock or its progress.", "key_point": "how much it will still cost to finish, or whether the planned total cost of $4,100,000 or the remaining $738,000 is enough.",
     "people": {
         "cfo": {"open": "Linnet Valley is 82 percent complete and follows the plan.", "confronted": {"problem": "Marek knows the site. The job list still has the old plan.", "fine": "Yes, the plan holds."}},
         "owner": {"open": "Every sewer job meets some rock. Marek has seen worse."},
         "sites": {"open": "The crew is doing well. We lay about 290 yards a month.",
                   "problem": "The plan is not enough. Every yard that was left on 30 September goes through rock and costs $1,750, everything included. Apart from those yards the job is done.",
                   "fine": "The plan is enough. We crossed the rock in September, and the money left in the plan covers every yard that is left. It is open field from here."}}},
    {"id": "alder_street", "title": "The surface of Alder Street has to be redone", "problem_in": "b", "effects": [0, round(MILES / 2 * 215_000), 0], "words": ["alder", "job 188", "resurfac", "repav", "relay", "warranty", "city of marlow"], "secret": ["215,000", "closed the file", "failed"],
     "about": "job 188, Alder Street, finished in 2024, and the city's test of its surface.", "key_point": "the result of the test, or whether Brockmere has to repair or pay for anything.",
     "people": {
         "cfo": {"open": "Alder Street was handed over in 2024 and is paid in full.", "confronted": {"problem": "Yes, we have the city's letter. The repair is not in our figures.", "fine": "Yes, that one is closed."}},
         "owner": {"open": "I drive over Alder Street every morning. It is a good road."},
         "sites": {"open": "The city took its samples in September. I have not been told the result."},
         "city": {"open": "We tested Alder Street in September, as we do with every new road after two years.",
                  "problem": "It failed. Brockmere has to relay half of its length by June. We accepted its rate for that, $215,000 a mile.",
                  "fine": "It passed. We closed the file on 18 September, and Brockmere owes nothing more on it."}}},
], [{"id": "storm", "title": "The insurance money for the storm was left in income", "effects": [-85_000, 0, 0], "words": ["storm", "insurance", "fenwick", "claim"],
    "proof": "Other income.csv books $85,000 from Fenwick Mutual for the storm on 19 June 2026. The seller adds back the full cost of $130,000 and keeps the payout in EBITDA."},
    {"id": "owner_pay", "title": "The owner runs the company without pay", "effects": [-190_000, 0, 0], "words": ["managing director", "owner pay", "owner's pay", "unpaid", "salary", "replacement", "recruiting", "pay list"],
     "proof": "Pay list, office.xlsx shows no pay for the managing director. The recruiter's letter of 3 August 2026 puts a hired one at $165,000 plus $25,000 a year."}],
    ["If the owner works without pay, the yearly cost of a hired replacement lowers EBITDA.", "Revenue on a running job is its price times cost so far divided by expected total cost. If the expected total cost changes, revenue so far is worked out again.",
     "The cost of putting right work that was handed over before 1 October 2025 is debt."])
