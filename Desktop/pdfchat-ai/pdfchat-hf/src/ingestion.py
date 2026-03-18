import os
import time
import json
from typing import List

from unstructured.partition.pdf import partition_pdf
from unstructured.chunking.title import chunk_by_title
from langchain_core.documents import Document
from groq import Groq

from src.config import (
    GROQ_API_KEY, LLM_MODEL, PDF_STRATEGY,
    CHUNK_MAX_CHARACTERS, CHUNK_NEW_AFTER_CHARS,
    MAX_RETRIES, RATE_LIMIT_WAIT
)

client = Groq(api_key=GROQ_API_KEY)


def partition_document(file_path: str) -> List:
    print(f" Partitioning: {os.path.basename(file_path)}")
    elements = partition_pdf(
        filename=file_path,
        strategy=PDF_STRATEGY,
        infer_table_structure=True,
        extract_image_block_types=["Image"],
        extract_image_block_to_payload=True
    )
    print(f" {len(elements)} elements extracted")
    return elements


def create_chunks_by_title(elements: List) -> List:
    chunks = chunk_by_title(
        elements,
        max_characters=CHUNK_MAX_CHARACTERS,
        new_after_n_chars=CHUNK_NEW_AFTER_CHARS,
        include_orig_elements=True
    )
    print(f" {len(chunks)} chunks created")
    return chunks


def separate_content_types(chunk) -> dict:
    content_data = {'text': chunk.text, 'tables': [], 'images': [], 'types': ['text']}
    if hasattr(chunk, 'metadata') and hasattr(chunk.metadata, 'orig_elements'):
        for element in chunk.metadata.orig_elements:
            etype = type(element).__name__
            if etype == 'Table':
                content_data['types'].append('table')
                content_data['tables'].append(getattr(element.metadata, 'text_as_html', element.text))
            elif etype == 'Image':
                if hasattr(element, 'metadata') and hasattr(element.metadata, 'image_base64'):
                    content_data['types'].append('image')
                    content_data['images'].append(element.metadata.image_base64)
    content_data['types'] = list(set(content_data['types']))
    return content_data


def create_ai_enhanced_summary(text: str, tables: List[str], images: List[str]) -> str:
    for attempt in range(MAX_RETRIES):
        try:
            prompt = f"You are creating a searchable description for document content retrieval.\n\nTEXT CONTENT:\n{text}\n\n"
            if tables:
                prompt += "TABLES:\n"
                for i, t in enumerate(tables):
                    prompt += f"Table {i+1}:\n{t}\n\n"
            if images:
                prompt += f"NOTE: {len(images)} diagram(s) present. Infer content from surrounding text.\n\n"
            prompt += """Generate a comprehensive searchable description covering:
1. Key facts, numbers, data points
2. Main topics and concepts
3. Questions this content could answer
4. Likely diagram content based on surrounding text
5. Alternative search terms

SEARCHABLE DESCRIPTION:"""

            response = client.chat.completions.create(
                model=LLM_MODEL,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=1000,
                temperature=0.3
            )
            return response.choices[0].message.content

        except Exception as e:
            if "429" in str(e) or "rate_limit" in str(e).lower():
                print(f" Rate limit. Waiting {RATE_LIMIT_WAIT}s... (attempt {attempt+1}/{MAX_RETRIES})")
                time.sleep(RATE_LIMIT_WAIT)
            else:
                print(f" Summary failed: {e}")
                break

    fallback = f"{text[:300]}..."
    if tables: fallback += f" [Tables: {len(tables)}]"
    if images: fallback += f" [Images: {len(images)}]"
    return fallback


def summarise_chunks(chunks, source_name: str = "uploaded_pdf") -> List[Document]:
    print(f"Summarising {len(chunks)} chunks...")
    documents = []
    for i, chunk in enumerate(chunks):
        print(f"   Chunk {i+1}/{len(chunks)}", end=" ")
        content_data = separate_content_types(chunk)
        if content_data['tables'] or content_data['images']:
            print("→ AI summary")
            enhanced = create_ai_enhanced_summary(content_data['text'], content_data['tables'], content_data['images'])
        else:
            print("→ raw text")
            enhanced = content_data['text']
        doc = Document(
            page_content=enhanced,
            metadata={
                "source": source_name,
                "original_content": json.dumps({
                    "raw_text": content_data['text'],
                    "tables_html": content_data['tables'],
                    "images_base64": content_data['images']
                })
            }
        )
        documents.append(doc)
    print(f" {len(documents)} documents ready")
    return documents


def run_ingestion_pipeline(file_path: str, source_name: str = None) -> List[Document]:
    if not source_name:
        source_name = os.path.basename(file_path)
    print(f"\n Ingestion pipeline: {source_name}")
    print("=" * 50)
    elements = partition_document(file_path)
    chunks   = create_chunks_by_title(elements)
    docs     = summarise_chunks(chunks, source_name=source_name)
    print(f" Done: {len(docs)} documents\n")
    return docs