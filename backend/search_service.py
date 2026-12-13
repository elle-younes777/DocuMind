
import re
import math
from collections import Counter

STOP_WORDS = set("""
a an the is are was were be been being
what which who where when why how
do does did can could would should
of in on at to for from with by
and or but about this that these those
it its me my you your tell explain
""".split())


def tokenize(text):
    return [
        word
        for word in re.findall(r"\w+", text.lower())
        if word not in STOP_WORDS
    ]


def chunk_pages(pages, size=220, overlap=40):
    chunks = []

    for page in pages:
        words = page["text"].split()

        for start in range(0, len(words), size - overlap):
            text = " ".join(words[start:start + size])

            if text.strip():
                chunks.append({
                    "page": page["page"],
                    "text": text
                })

            if start + size >= len(words):
                break

    return chunks


def search_document(question, pages, top_k=4, history=None):
    chunks = chunk_pages(pages)

    if not chunks:
        return []

    query = tokenize(question)

    if history:
        previous_questions = [
            message["content"]
            for message in history[-4:]
            if message["role"] == "user"
        ]

        for previous in previous_questions:
            query.extend(tokenize(previous))

    if not query:
        return chunks[:top_k]

    tokenized = [tokenize(chunk["text"]) for chunk in chunks]

    frequencies = [
        Counter(tokens)
        for tokens in tokenized
    ]

    total = len(chunks)

    average_length = max(
        sum(len(tokens) for tokens in tokenized) / total,
        1
    )

    results = []
    k1 = 1.5
    b = 0.75

    document_frequency = {
        word: sum(
            word in frequency
            for frequency in frequencies
        )
        for word in set(query)
    }

    for index, chunk in enumerate(chunks):
        score = 0
        frequency = frequencies[index]
        length = len(tokenized[index])

        for word in set(query):
            tf = frequency[word]

            if not tf:
                continue

            df = document_frequency[word]

            idf = math.log(
                1 + (total - df + 0.5) / (df + 0.5)
            )

            denominator = tf + k1 * (
                1 - b + b * length / average_length
            )

            score += idf * tf * (k1 + 1) / denominator

        if score > 0:
            results.append({
                **chunk,
                "score": score
            })

    results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    if not results:
        return chunks[:top_k]

    return results[:top_k]
