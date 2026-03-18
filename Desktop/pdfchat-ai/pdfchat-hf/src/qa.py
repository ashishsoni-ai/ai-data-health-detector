import json
from typing import List, Tuple

from langchain_chroma import Chroma
from groq import Groq

from src.config import (
    GROQ_API_KEY, LLM_MODEL,
    MAX_TOKENS, TEMPERATURE, RETRIEVAL_TOP_K
)

client = Groq(api_key=GROQ_API_KEY)


def generate_answer(vectorstore: Chroma, query: str, chat_history: List[dict]) -> Tuple[str, List[str]]:
    retriever = vectorstore.as_retriever(search_kwargs={"k": RETRIEVAL_TOP_K})
    chunks    = retriever.invoke(query)
    sources   = list(set(c.metadata.get("source", "Unknown") for c in chunks))

    prompt = f"Based on the following documents, answer this question: {query}\n\nDOCUMENTS:\n"

    for i, chunk in enumerate(chunks):
        source = chunk.metadata.get("source", f"Document {i+1}")
        prompt += f"--- Document {i+1} (from: {source}) ---\n"
        if "original_content" in chunk.metadata:
            data     = json.loads(chunk.metadata["original_content"])
            raw_text = data.get("raw_text", "")
            tables   = data.get("tables_html", [])
            images   = data.get("images_base64", [])
            if raw_text:
                prompt += f"TEXT:\n{raw_text}\n\n"
            if tables:
                prompt += "TABLES:\n"
                for j, t in enumerate(tables):
                    prompt += f"Table {j+1}:\n{t}\n\n"
            if images:
                prompt += f"NOTE: {len(images)} diagram(s) — infer from surrounding text.\n\n"
        prompt += "\n"

    if chat_history:
        prompt += "\nPREVIOUS CONVERSATION:\n"
        for msg in chat_history[-6:]:
            role = "User" if msg["role"] == "user" else "Assistant"
            prompt += f"{role}: {msg['content']}\n"

    prompt += "\nProvide a clear, comprehensive answer. If insufficient info, say so.\n\nANSWER:"

    response = client.chat.completions.create(
        model=LLM_MODEL,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=MAX_TOKENS,
        temperature=TEMPERATURE
    )
    return response.choices[0].message.content, sources
