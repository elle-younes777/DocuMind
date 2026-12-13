import re
from collections import Counter

def search_document(question, pages, top_k=3):
    stop_words = {
        "what", "is", "the", "a", "an", "of", "in", "to", "and",
        "how", "does", "are", "do", "for", "on", "with", "about",
        "tell", "me", "explain"
    }

    keywords = set(re.findall(r"\w+", question.lower())) - stop_words
    results = []

    for page in pages:
        text = page["text"]
        words = Counter(re.findall(r"\w+", text.lower()))
        score = sum(words[word] for word in keywords)

        if score > 0:
            results.append({
                "page": page["page"],
                "text": text,
                "score": score
            })

    results.sort(key=lambda item: item["score"], reverse=True)
    return results[:top_k]