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
    niches = ["finance", "saas", "tech", "health", "casino", "general"]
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