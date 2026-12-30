import json
import os
import re

def classify_email(text):
    text = text.lower()
    # client wording first, but "are you looking for..." is a vendor offering
    looking = re.search(r"(?<!you )(?<!you are )(?<!you're )looking for", text)
    if looking or "need sites" in text or "send list" in text:
        return "client"
    if "guest post" in text or "link insertion" in text or "gp price" in text:
        return "vendor"
    if extract_price(text) is not None and find_site(extract_domain(text)):
        return "vendor"
    return "other"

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

MARGIN_PERCENT = 30

def process_email(text):
    kind = classify_email(text)
    if kind == "vendor":
        return handle_vendor_and_save(text)
    if kind == "client":
        niche = extract_niche(text)
        return f"Hi, here are matching {niche} sites:\n" + quote_client_saved(niche)
    return None  # no reply

def load_sites():
    if not os.path.exists("sites.json"):
        return []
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

def extract_domain(text):
    # skips http(s):// and www. so every form of a site gives the same domain
    match = re.search(r"(?:https?://)?(?:www\.)?((?:[a-z0-9-]+\.)+[a-z]{2,})", text, re.I)
    if match:
        return match.group(1).lower()
    return None

def find_site(domain):
    for site in load_sites():
        if site["domain"] == domain:
            return site
    return None

def resolve_niche(text):
    domain = extract_domain(text)
    site = find_site(domain)
    if site:
        return site["niche"]
    if domain:
        # ignore the domain itself, so "healthtech.com" does not count as "tech"
        text = text.lower().replace(domain, "")
    return extract_niche(text)

def handle_vendor_and_save(text):
    niche = resolve_niche(text)
    reply = process_vendor_email(text, niche)
    if reply.startswith("accept"):
        domain = extract_domain(text)
        if domain is None:
            return "ask_domain: Thanks, which site is this price for? Please send the URL."
        site = {
            "domain": domain,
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

def extract_dr(text):
    match = re.search(r"DR\s*(\d+)", text, re.I)
    return int(match.group(1)) if match else 0

def extract_traffic(text):
    match = re.search(r"traffic\s*(\d+)", text, re.I)
    return int(match.group(1)) if match else 0
