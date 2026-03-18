import os
import shutil
from typing import List

from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.documents import Document

from src.config import EMBEDDING_MODEL, CHROMA_DB_DIR

print("Loading embedding model...")
embedding_model = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
print(f"Embeddings ready: {EMBEDDING_MODEL}")


def create_vector_store(documents: List[Document], persist_directory: str = CHROMA_DB_DIR) -> Chroma:
    print(f"Creating vector store ({len(documents)} docs)...")
    if os.path.exists(persist_directory):
        shutil.rmtree(persist_directory)
    vectorstore = Chroma.from_documents(
        documents=documents,
        embedding=embedding_model,
        persist_directory=persist_directory,
        collection_metadata={"hnsw:space": "cosine"}
    )
    print(f"Saved to {persist_directory}")
    return vectorstore


def add_to_vector_store(documents: List[Document], persist_directory: str = CHROMA_DB_DIR) -> Chroma:
    if not os.path.exists(persist_directory):
        return create_vector_store(documents, persist_directory)
    print(f"Adding {len(documents)} docs to existing store...")
    vectorstore = Chroma(
        persist_directory=persist_directory,
        embedding_function=embedding_model,
        collection_metadata={"hnsw:space": "cosine"}
    )
    vectorstore.add_documents(documents)
    print(f" Total chunks: {vectorstore._collection.count()}")
    return vectorstore


def load_vector_store(persist_directory: str = CHROMA_DB_DIR) -> Chroma:
    if not os.path.exists(persist_directory):
        raise FileNotFoundError(f"No vector store at: {persist_directory}")
    print(f" Loading from {persist_directory}...")
    vectorstore = Chroma(
        persist_directory=persist_directory,
        embedding_function=embedding_model,
        collection_metadata={"hnsw:space": "cosine"}
    )
    print(f" Loaded — {vectorstore._collection.count()} chunks")
    return vectorstore


def vector_store_exists(persist_directory: str = CHROMA_DB_DIR) -> bool:
    return os.path.exists(persist_directory) and len(os.listdir(persist_directory)) > 0


def get_source_files(vectorstore: Chroma) -> List[str]:
    try:
        results = vectorstore._collection.get(include=["metadatas"])
        return sorted(set(m.get("source", "Unknown") for m in results["metadatas"]))
    except Exception:
        return []