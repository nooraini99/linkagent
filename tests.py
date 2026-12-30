"""Run with: python tests.py

Works in a temporary folder, so the real sites.json is never touched.
"""
import json
import os
import sys
import tempfile

sys.dont_write_bytecode = True
import main

START_SITES = [
    {"domain": "financeblog.com", "niche": "finance", "dr": 50, "traffic": 20000, "vendor_price": 200},
    {"domain": "techsite.com", "niche": "tech", "dr": 45, "traffic": 15000, "vendor_price": 120},
    {"domain": "moneydaily.com", "niche": "finance", "dr": 60, "traffic": 40000, "vendor_price": 250},
]

FINANCE_QUOTE = (
    "financeblog.com - DR50 - 20000 traffic - $260\n"
    "moneydaily.com - DR60 - 40000 traffic - $325"
)

failed = 0

def check(name, actual, expected):
    global failed
    if actual == expected:
        print(f"PASS  {name}")
    else:
        failed += 1
        print(f"FAIL  {name}\n      expected: {expected!r}\n      got:      {actual!r}")

def run_tests():
    check("classify vendor", main.classify_email("Hi, guest post price is $200"), "vendor")
    check("classify client", main.classify_email("Hi, I need sites in finance niche"), "client")
    check("classify other", main.classify_email("Hello, how are you"), "other")

    check("extract price", main.extract_price("GP price is $200"), 200)
    check("extract niche", main.extract_niche("Site is in finance niche"), "finance")
    check("extract domain", main.extract_domain("Site: newfinance.com GP price is $200"), "newfinance.com")
    check("extract DR", main.extract_dr("DR 50 traffic 20000"), 50)
    check("extract traffic", main.extract_traffic("DR 50 traffic 20000"), 20000)

    check("decide accept", main.decide(200, "finance"), "accept")
    check("decide negotiate", main.decide(300, "finance"), "negotiate")
    check("decide reject", main.decide(600, "finance"), "reject")

    check("vendor accept", main.process_vendor_email("Finance site, GP price is $200"),
          "accept: Okay, $200 works for finance. I will add it to my list.")
    check("vendor negotiate", main.process_vendor_email("Finance site, GP price is $300"),
          "negotiate: That is high for finance. I can do $250 if that works.")
    check("vendor reject", main.process_vendor_email("Finance site, GP price is $600"),
          "reject: Thanks, $600 will not work for my finance clients.")
    check("vendor ask price", main.process_vendor_email("Finance site available"),
          "ask_price: Hi, what is your best GP and LI price? Dofollow?")

    check("client quote", main.quote_client_saved("finance"), FINANCE_QUOTE)
    check("process vendor email", main.process_email("Hi, guest post on finance site, GP price is $300"),
          "negotiate: That is high for finance. I can do $250 if that works.")
    check("process client email", main.process_email("Hi, I need sites in finance niche, send list"),
          "Hi, here are matching finance sites:\n" + FINANCE_QUOTE)

    fitlife = "Site: fitlife.com health DR 40 traffic 15000 GP price is $150"
    check("count at start", len(main.load_sites()), 3)
    check("new site saved", main.handle_vendor_and_save(fitlife),
          "accept: Okay, $150 works for health. I will add it to my list. Saved to sites.json.")
    check("count after save", len(main.load_sites()), 4)
    check("same site again", main.handle_vendor_and_save(fitlife),
          "accept: Okay, $150 works for health. fitlife.com is already in my list.")
    check("count stays same", len(main.load_sites()), 4)

    # full flow through process_email
    check("flow: accept reply", main.process_email("Guest post on newfinance.com finance DR 50 traffic 20000 GP price is $200"),
          "accept: Okay, $200 works for finance. I will add it to my list. Saved to sites.json.")
    check("flow: accept saves site", main.find_site("newfinance.com"),
          {"domain": "newfinance.com", "niche": "finance", "dr": 50, "traffic": 20000, "vendor_price": 200})
    check("flow: lower price reply", main.process_email("newfinance.com GP price is $180"),
          "accept: Okay, $180 works for finance. newfinance.com price updated to $180.")
    check("flow: lower price updates site", main.find_site("newfinance.com")["vendor_price"], 180)

    before = main.load_sites()
    check("flow: negotiate reply", main.process_email("newfinance.com GP price is $300"),
          "negotiate: That is high for finance. I can do $250 if that works.")
    check("flow: negotiate keeps saved price", main.load_sites(), before)
    main.process_email("Guest post on pricey.com finance GP price is $300")
    check("flow: negotiate does not save new site", main.load_sites(), before)
    check("flow: reject reply", main.process_email("newfinance.com GP price is $600"),
          "reject: Thanks, $600 will not work for my finance clients.")
    check("flow: reject keeps saved price", main.load_sites(), before)

    check("flow: client quote uses saved sites", main.process_email("Hi, I need sites in finance niche"),
          "Hi, here are matching finance sites:\n" + FINANCE_QUOTE + "\nnewfinance.com - DR50 - 20000 traffic - $234")
    check("flow: client email saves nothing", main.load_sites(), before)
    check("flow: other gets no reply", main.process_email("Hello, how are you"), None)
    check("flow: other saves nothing", main.load_sites(), before)

    # client wording wins over vendor words, domains and prices
    client = "looking for guest post on health sites like bigbrand.com, budget $80"
    check("client first: classify", main.classify_email(client), "client")
    check("client first: gets health quote", main.process_email(client),
          "Hi, here are matching health sites:\nfitlife.com - DR40 - 15000 traffic - $195")
    main.process_email("looking for sites like fitlife.com, budget $80")
    check("client first: saves nothing", main.load_sites(), before)
    check("vendor asking 'are you looking for'",
          main.classify_email("Are you looking for guest posts? mysite.com GP price is $90"), "vendor")

    # an email with no domain is never saved
    check("no domain: no vendor words", main.process_email("budget $80"), None)
    check("no domain: asks for site", main.process_email("Guest post, budget $80"),
          "ask_domain: Thanks, which site is this price for? Please send the URL.")
    check("no domain: saves nothing", main.load_sites(), before)

    # a saved domain with a price is a vendor, even without vendor words
    check("known domain: reply", main.process_email("fitlife.com $105"),
          "accept: Okay, $105 works for health. fitlife.com price updated to $105.")
    check("known domain: price saved", main.find_site("fitlife.com")["vendor_price"], 105)
    check("known domain: count stays same", len(main.load_sites()), len(before))
    check("unknown domain, no vendor words", main.process_email("unknownsite.com $90"), None)
    check("known domain without price", main.process_email("I saw fitlife.com today"), None)

if __name__ == "__main__":
    start_dir = os.getcwd()
    with tempfile.TemporaryDirectory() as folder:
        os.chdir(folder)
        try:
            with open("sites.json", "w") as f:
                json.dump(START_SITES, f)
            run_tests()
        finally:
            os.chdir(start_dir)
    print("---")
    print(f"{failed} FAILED" if failed else "ALL PASSED")
    sys.exit(1 if failed else 0)
