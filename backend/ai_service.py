import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

api_key = os.getenv("POLLINATIONS_API_KEY")

if not api_key:
    raise ValueError("Pollinations API key is missing.")

client = OpenAI(
    api_key=api_key,
    base_url="https://gen.pollinations.ai/v1"
)

def ask_ai(question, context_chunks):
    context_text = "\n\n".join(
       [f"Page {chunk['page']}:\n{chunk['text'][:2000]}"
     for chunk in context_chunks]
    )

    prompt = f"""
You are a document assistant.

Answer the user's question using ONLY the document context below.
If the answer is not found in the context, say:
"I could not find the answer in the uploaded document."

Document context:
{context_text}

User question:
{question}

Rules:
- Give a clear answer.
- At the end, include source pages like: Sources: page 3, page 5
- Do not invent information.
"""

    response = client.chat.completions.create(
        model="openai/gpt-5-nano",
        messages=[
            {"role": "user", "content": prompt}
        ],
        max_tokens=4000
    )

    return response.choices[0].message.content