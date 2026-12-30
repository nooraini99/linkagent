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