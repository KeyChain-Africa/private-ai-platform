import gradio as gr
from pypdf import PdfReader
from huggingface_hub import hf_hub_download
from llama_cpp import Llama

print("Chargement du modèle IA local SOLUTECH...")
model_path = hf_hub_download(
    repo_id="Qwen/Qwen2.5-0.5B-Instruct-GGUF",
    filename="qwen2.5-0.5b-instruct-q4_k_m.gguf"
)
llm = Llama(model_path=model_path, n_ctx=4096, verbose=False)

def lire_fichier(fichier):
    if fichier is None:
        return ""
    if fichier.name.endswith(".pdf"):
        reader = PdfReader(fichier.name)
        return "\n".join([page.extract_text() for page in reader.pages])
    with open(fichier.name, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()

def repondre(message, historique, fichier):
    contexte_doc = lire_fichier(fichier)
    prompt_systeme = "Tu es l'assistant IA privé de l'entreprise SOLUTECH. Réponds en français de façon claire et professionnelle."
    if contexte_doc:
        prompt_systeme += f"\n\nBase ta réponse sur ce document interne de l'entreprise :\n{contexte_doc[:4000]}"

    messages = [{"role": "system", "content": prompt_systeme}]
    for user_msg, bot_msg in historique:
        messages.append({"role": "user", "content": user_msg})
        messages.append({"role": "assistant", "content": bot_msg})
    messages.append({"role": "user", "content": message})

    out = llm.create_chat_completion(messages=messages, max_tokens=512)
    return out["choices"][0]["message"]["content"]

with gr.Blocks(theme=gr.themes.Soft(), title="SOLUTECH - IA Privée") as demo:
    gr.Markdown("# 🤖 Assistant IA Privé — SOLUTECH\n*Plateforme interne sécurisée • 100 % hébergée en local*")
    with gr.Row():
        with gr.Column(scale=1):
            fichier_input = gr.File(label="📄 Charger un document interne (PDF, TXT)", file_types=[".pdf", ".txt", ".md", ".csv"])
            gr.Markdown("### État du système\n- **Moteur :** Inférence Locale Python\n- **Modèle :** Qwen 2.5 Instruct\n- **Confidentialité :** 100 % Hors-Ligne")
        with gr.Column(scale=3):
            gr.ChatInterface(fn=repondre, additional_inputs=[fichier_input])

demo.launch(server_name="127.0.0.1", server_port=7860)
