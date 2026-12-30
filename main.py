def classify_email(text):
    text = text.lower()
    if "guest post" in text or "link insertion" in text or "gp price" in text:
        return "vendor"
    if "need sites" in text or "looking for" in text or "send list" in text:
        return "client"
    return "other"

# test
print(classify_email("Hi, guest post price is $200"))
print(classify_email("Hi, I need sites in finance niche"))
print(classify_email("Hello, how are you"))

import re

def extract_price(text):
    match = re.search(r"\$(\d+)", text)
    if match:
        return int(match.group(1))
    return None

def extract_niche(text):
    text = text.lower()
    niches = ["finance", "saas", "tech", "health", "travel", "casino"]
    for niche in niches:
        if niche in text:
            return niche
    return "general"

print(extract_price("GP price is $200"))
print(extract_niche("Site is in finance niche"))

# Example limits only - user will set their own
NICHE_LIMITS = {
    "general": 100,
    "tech": 150,
    "saas": 200,
    "health": 200,
    "travel": 150,
    "finance": 250,
    "casino": 400,
}

def decide(price, niche):
    limit = NICHE_LIMITS.get(niche, 100)
    if price <= limit:
        return "accept"
    if price <= limit * 1.5:
        return "negotiate"
    return "reject"

print(decide(200, "finance"))
print(decide(300, "finance"))
print(decide(600, "finance"))

def process_vendor_email(text, niche=None):
    price = extract_price(text)
    niche = niche or extract_niche(text)
    if price is None:
        return "ask_price: Hi, what is your best GP and LI price? Dofollow?"
    action = decide(price, niche)
    limit = NICHE_LIMITS.get(niche, 100)
    if action == "accept":
        return f"accept: Okay, ${price} works for {niche}. I will add it to my list."
    if action == "negotiate":
        return f"negotiate: That is high for {niche}. I can do ${limit} if that works."
    return f"reject: Thanks, ${price} will not work for my {niche} clients."

print(process_vendor_email("Finance site, GP price is $200"))
print(process_vendor_email("Finance site, GP price is $300"))
print(process_vendor_email("Finance site, GP price is $600"))
print(process_vendor_email("Finance site available"))

SITES = [
    {"domain": "financeblog.com", "niche": "finance", "dr": 50, "traffic": 20000, "vendor_price": 200},
    {"domain": "techsite.com", "niche": "tech", "dr": 45, "traffic": 15000, "vendor_price": 120},
    {"domain": "moneydaily.com", "niche": "finance", "dr": 60, "traffic": 40000, "vendor_price": 250},
]

MARGIN_PERCENT = 30

def quote_client(niche):
    lines = []
    for site in SITES:
        if site["niche"] == niche:
            client_price = int(site["vendor_price"] * (1 + MARGIN_PERCENT / 100))
            lines.append(f'{site["domain"]} - DR{site["dr"]} - {site["traffic"]} traffic - ${client_price}')
    if not lines:
        return "No matching sites yet."
    return "\n".join(lines)

print(quote_client("finance"))

def process_email(text):
    kind = classify_email(text)
    if kind == "vendor":
        return process_vendor_email(text)
    if kind == "client":
        niche = extract_niche(text)
        return f"Hi, here are matching {niche} sites:\n" + quote_client(niche)
    return "other: ignore"

print("---")
print(process_email("Hi, guest post on finance site, GP price is $300"))
print(process_email("Hi, I need sites in finance niche, send list"))

import json
import os

def load_sites():
    if not os.path.exists("sites.json"):
        return SITES
    with open("sites.json") as f:
        return json.load(f)

def write_sites(sites):
    with open("sites.json", "w") as f:
        json.dump(sites, f, indent=2)

def save_site(site):
    sites = load_sites()
    for s in sites:
        if s["domain"] == site["domain"]:
            old = dict(s)
            s["vendor_price"] = site["vendor_price"]
            # 0 means the email did not mention it, so keep the saved value
            s["dr"] = site["dr"] or s["dr"]
            s["traffic"] = site["traffic"] or s["traffic"]
            if s == old:
                return "unchanged"
            write_sites(sites)
            if s["vendor_price"] != old["vendor_price"]:
                return "price_updated"
            return "stats_updated"
    sites.append(site)
    write_sites(sites)
    return "saved"

print("---")
print(len(load_sites()))

def extract_domain(text):
    # skips http(s):// and www. so every form of a site gives the same domain
    match = re.search(r"(?:https?://)?(?:www\.)?((?:[a-z0-9-]+\.)+[a-z]{2,})", text, re.I)
    if match:
        return match.group(1).lower()
    return None

print(extract_domain("Site: newfinance.com GP price is $200"))

def resolve_niche(text):
    domain = extract_domain(text)
    for site in load_sites():
        if site["domain"] == domain:
            return site["niche"]
    if domain:
        # ignore the domain itself, so "healthtech.com" does not count as "tech"
        text = text.lower().replace(domain, "")
    return extract_niche(text)

def handle_vendor_and_save(text):
    niche = resolve_niche(text)
    reply = process_vendor_email(text, niche)
    if reply.startswith("accept"):
        site = {
            "domain": extract_domain(text),
            "niche": niche,
            "dr": extract_dr(text),
            "traffic": extract_traffic(text),
            "vendor_price": extract_price(text),
        }
        result = save_site(site)
        if result == "saved":
            return reply + " Saved to sites.json."
        okay = f'accept: Okay, ${site["vendor_price"]} works for {site["niche"]}. {site["domain"]}'
        if result == "price_updated":
            return f'{okay} price updated to ${site["vendor_price"]}.'
        if result == "stats_updated":
            return f"{okay} stats updated."
        return f"{okay} is already in my list."
    return reply


def quote_client_saved(niche):
    lines = []
    for site in load_sites():
        if site["niche"] == niche:
            client_price = int(site["vendor_price"] * (1 + MARGIN_PERCENT / 100))
            lines.append(f'{site["domain"]} - DR{site["dr"]} - {site["traffic"]} traffic - ${client_price}')
    return "\n".join(lines) if lines else "No matching sites yet."

print(quote_client_saved("finance"))

def extract_dr(text):
    match = re.search(r"DR\s*(\d+)", text, re.I)
    return int(match.group(1)) if match else 0

def extract_traffic(text):
    match = re.search(r"traffic\s*(\d+)", text, re.I)
    return int(match.group(1)) if match else 0

print(extract_dr("DR 50 traffic 20000"))
print(extract_traffic("DR 50 traffic 20000"))
print(handle_vendor_and_save("Site: fitlife.com health DR 40 traffic 15000 GP price is $150"))
print(len(load_sites()))
