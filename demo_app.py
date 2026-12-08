import re
import gradio as gr
from pypdf import PdfReader
from docx import Document
from huggingface_hub import hf_hub_download
from llama_cpp import Llama

print("Chargement du modèle IA local SOLUTECH...")
model_path = hf_hub_download(
    repo_id="Qwen/Qwen2.5-0.5B-Instruct-GGUF",
    filename="qwen2.5-0.5b-instruct-q4_k_m.gguf"
)
llm = Llama(model_path=model_path, n_ctx=4096, verbose=False)

DOCUMENT_ACTUEL = {"nom": "", "chunks": []}

def charger_document(fichier):
    if fichier is None:
        DOCUMENT_ACTUEL["nom"] = ""
        DOCUMENT_ACTUEL["chunks"] = []
        return "Aucun document chargé."
    
    chemin = fichier if isinstance(fichier, str) else fichier.name
    nom_fichier = chemin.split("/")[-1]
    texte = ""

    if chemin.lower().endswith(".pdf"):
        reader = PdfReader(chemin)
        texte = "\n".join([page.extract_text() or "" for page in reader.pages])
    elif chemin.lower().endswith(".docx"):
        doc = Document(chemin)
        paragraphes = [p.text for p in doc.paragraphs if p.text.strip()]
        tableaux = []
        for table in doc.tables:
            for row in table.rows:
                tableaux.append(" | ".join([cell.text.strip() for cell in row.cells]))
        texte = "\n".join(paragraphes + tableaux)
    else:
        with open(chemin, "r", encoding="utf-8", errors="ignore") as f:
            texte = f.read()

    # Découpage du document en blocs de 800 caractères (Chunking RAG)
    taille = 800
    chunks = [texte[i:i+taille] for i in range(0, len(texte), taille)]
    DOCUMENT_ACTUEL["nom"] = nom_fichier
    DOCUMENT_ACTUEL["chunks"] = chunks
    return f"✅ Document indexé : **{nom_fichier}** ({len(texte)} caractères • {len(chunks)} segments)"

def rechercher_passages(question, chunks, top_k=4):
    if not chunks:
        return ""
    mots = set(re.findall(r'\w{4,}', question.lower()))
    scores = []
    for idx, chunk in enumerate(chunks):
        chunk_lower = chunk.lower()
        score = sum(1 for m in mots if m in chunk_lower)
        # Bonus léger pour les premiers segments (introduction/objectifs)
        if idx < 3:
            score += 0.5
        scores.append((score, chunk))
    scores.sort(key=lambda x: x[0], reverse=True)
    meilleurs = [c for _, c in scores[:top_k]]
    return "\n---\n".join(meilleurs)

def repondre(message, historique):
    try:
        extrait = rechercher_passages(message, DOCUMENT_ACTUEL["chunks"])
        if extrait:
            contenu = (
                f"Voici des extraits officiels du document interne '{DOCUMENT_ACTUEL['nom']}' :\n"
                f"{extrait}\n\n"
                f"Consigne : Réponds directement et précisément à la question suivante en français en utilisant UNIQUEMENT les extraits ci-dessus. Ne demande pas le fichier, tu l'as déjà.\n"
                f"Question : {message}"
            )
        else:
            contenu = str(message)

        messages = [
            {"role": "system", "content": "Tu es l'assistant IA privé de SOLUTECH. Tu analyses les extraits fournis et tu réponds directement avec les faits."},
            {"role": "user", "content": contenu}
        ]

        out = llm.create_chat_completion(messages=messages, max_tokens=400, temperature=0.1)
        return out["choices"][0]["message"]["content"]
    except Exception as e:
        return f"Erreur technique : {str(e)}"

with gr.Blocks(title="SOLUTECH - IA Privée") as demo:
    gr.Markdown("# 🤖 Assistant IA Privé — SOLUTECH\n*Plateforme interne sécurisée • 100 % hébergée en local*")
    with gr.Row():
        with gr.Column(scale=1):
            fichier_input = gr.File(
                label="📄 Charger un document interne (PDF, DOCX, TXT)",
                file_types=[".pdf", ".docx", ".txt", ".md", ".csv"]
            )
            statut_doc = gr.Markdown("Aucun document chargé.")
            fichier_input.change(fn=charger_document, inputs=[fichier_input], outputs=[statut_doc])
            gr.Markdown(
                "---\n### État du système\n"
                "- **Moteur :** Inférence Locale + RAG\n"
                "- **Modèle :** Qwen 2.5 Instruct\n"
                "- **Confidentialité :** 100 % Hors-Ligne"
            )
        with gr.Column(scale=3):
            gr.ChatInterface(fn=repondre)

demo.launch(server_name="127.0.0.1", server_port=7860)
