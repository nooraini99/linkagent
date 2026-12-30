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
