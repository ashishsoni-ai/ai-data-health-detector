import os
import gradio as gr

from src.ingestion import run_ingestion_pipeline
from src.vectorstore import (
    create_vector_store,
    add_to_vector_store,
    load_vector_store,
    vector_store_exists,
    get_source_files
)
from src.qa import generate_answer
from src.config import CHROMA_DB_DIR

vectorstore = None

if vector_store_exists(CHROMA_DB_DIR):
    try:
        vectorstore = load_vector_store(CHROMA_DB_DIR)
    except Exception as e:
        print(f" Could not load existing DB: {e}")


def get_file_table():
    if vectorstore is None:
        return []
    return [[s] for s in get_source_files(vectorstore)]


def process_pdfs(files, add_to_existing, progress=gr.Progress()):
    global vectorstore
    if not files:
        return " No files uploaded.", get_file_table()

    all_docs   = []
    file_names = []

    for i, file in enumerate(files):
        name = os.path.basename(file.name)
        progress(i / len(files), desc=f"Processing {name}...")
        try:
            docs = run_ingestion_pipeline(file.name, source_name=name)
            all_docs.extend(docs)
            file_names.append(name)
        except Exception as e:
            return f" Error on {name}: {str(e)}", get_file_table()

    progress(0.9, desc="Building vector store...")
    if add_to_existing and vectorstore is not None:
        vectorstore = add_to_vector_store(all_docs, CHROMA_DB_DIR)
        action = "updated"
    else:
        vectorstore = create_vector_store(all_docs, CHROMA_DB_DIR)
        action = "created"

    progress(1.0, desc="Done!")
    status  = f" Vector store {action}!\n"
    status += f" Files: {', '.join(file_names)}\n"
    status += f" Chunks: {len(all_docs)}\n"
    status += f" Saved to: {CHROMA_DB_DIR}"
    return status, get_file_table()


def answer_question(query, chat_history):
    global vectorstore

    if not query.strip():
        return chat_history, ""

    if vectorstore is None:
        chat_history.append({"role": "user", "content": query})
        chat_history.append({"role": "assistant", "content": " No PDF loaded. Please upload and process a PDF first."})
        return chat_history, ""

    try:
        answer, sources = generate_answer(vectorstore, query, chat_history)
        if sources:
            answer += f"\n\n📚 **Sources:** {', '.join(sources)}"
        chat_history.append({"role": "user", "content": query})
        chat_history.append({"role": "assistant", "content": answer})
    except Exception as e:
        chat_history.append({"role": "user", "content": query})
        chat_history.append({"role": "assistant", "content": f" Error: {str(e)}"})

    return chat_history, ""


def reload_db():
    global vectorstore
    try:
        vectorstore = load_vector_store(CHROMA_DB_DIR)
        count = vectorstore._collection.count()
        return f" Reloaded — {count} chunks ready", get_file_table()
    except FileNotFoundError:
        return " No saved DB found. Process PDFs first.", []
    except Exception as e:
        return f" Error: {str(e)}", []


with gr.Blocks() as demo:
    gr.Markdown("""
    #  PDF Chat Assistant
    Upload PDFs → Ask Questions → Get AI Answers
    **Stack:** Groq LLaMA 3.3 · HuggingFace Embeddings · ChromaDB · Unstructured
    """)

    with gr.Row():
        with gr.Column(scale=1):
            gr.Markdown("##  Upload PDFs")
            file_upload = gr.File(label="Select PDF files", file_types=[".pdf"], file_count="multiple")
            add_existing_chk = gr.Checkbox(label=" Add to existing vector store", value=False)
            process_btn = gr.Button(" Process PDFs", variant="primary")
            status_box  = gr.Textbox(label="Status", lines=5, interactive=False, placeholder="Upload PDFs and click Process...")
            gr.Markdown("---")
            gr.Markdown("##  Reload Saved DB")
            reload_btn    = gr.Button(" Reload from Disk", variant="secondary")
            reload_status = gr.Textbox(label="Reload Status", lines=2, interactive=False)
            gr.Markdown("##  Loaded Files")
            file_table = gr.Dataframe(headers=["Source Files"], datatype=["str"], interactive=False, value=get_file_table())

        with gr.Column(scale=2):
            gr.Markdown("##  Chat with your PDFs")
            chatbot = gr.Chatbot(height=500, type="messages")
            with gr.Row():
                query_input = gr.Textbox(label="Your Question", placeholder="Ask anything about your PDFs...", lines=2, scale=4)
                submit_btn  = gr.Button("Send ", variant="primary", scale=1)
            clear_btn = gr.Button("🧹 Clear Chat")
            gr.Markdown("### Example Questions")
            gr.Examples(
                examples=[
                    ["What is the main topic of this document?"],
                    ["Summarize the key points"],
                    ["What are the important concepts explained?"],
                    ["List all chapters or sections covered"],
                ],
                inputs=query_input
            )

    process_btn.click(fn=process_pdfs, inputs=[file_upload, add_existing_chk], outputs=[status_box, file_table])
    reload_btn.click(fn=reload_db, outputs=[reload_status, file_table])
    submit_btn.click(fn=answer_question, inputs=[query_input, chatbot], outputs=[chatbot, query_input])
    query_input.submit(fn=answer_question, inputs=[query_input, chatbot], outputs=[chatbot, query_input])
    clear_btn.click(fn=lambda: ([], ""), outputs=[chatbot, query_input])


if __name__ == "__main__":
    demo.launch()