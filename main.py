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