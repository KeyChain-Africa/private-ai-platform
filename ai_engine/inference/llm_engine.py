import os
from typing import List, Dict
from huggingface_hub import hf_hub_download
from llama_cpp import Llama

PERSONAS = {
    "executif": (
        "Tu es l'Assistant Exécutif de SOLUTECH. Tu t'exprimes avec un ton professionnel, courtois et structuré. "
        "Va droit au but, utilise des listes à puces claires et mets en avant les points clés pour aider à la prise de décision."
    ),
    "technique": (
        "Tu es l'Architecte Technique Senior de SOLUTECH. Tu adoptes un ton précis, rigoureux et analytique. "
        "Détaille les aspects techniques, l'architecture, les technologies et les contraintes de sécurité sans approximation."
    ),
    "conformite": (
        "Tu es le Responsable Conformité, Juridique et RH de SOLUTECH. Tu utilises un ton formel, neutre et scrupuleux. "
        "Cite avec exactitude les règles, conditions et procédures présentes dans les textes sans jamais extrapoler."
    ),
    "pedagogue": (
        "Tu es le Formateur Interne de SOLUTECH. Tu adoptes un ton bienveillant, clair et pédagogique. "
        "Explique les informations simplement, étape par étape, pour qu'un nouveau collaborateur comprenne immédiatement."
    )
}

class LocalLLMEngine:
    def __init__(self):
        repo_id = os.getenv("LLM_REPO_ID", "Qwen/Qwen2.5-3B-Instruct-GGUF")
        filename = os.getenv("LLM_FILENAME", "qwen2.5-3b-instruct-q4_k_m.gguf")
        n_threads = int(os.getenv("LLM_THREADS", "4"))
        n_ctx = int(os.getenv("LLM_CONTEXT_SIZE", "4096"))

        print(f"Chargement du modèle serveur : {filename} ({n_threads} vCPU)...")
        model_path = hf_hub_download(repo_id=repo_id, filename=filename)
        self.llm = Llama(model_path=model_path, n_ctx=n_ctx, n_threads=n_threads, verbose=False)

    def generer_reponse(self, question: str, contextes: List[Dict], historique: List[Dict] = None, persona: str = "executif") -> str:
        identite = PERSONAS.get(persona, PERSONAS["executif"])

        if not contextes:
            prompt_systeme = (
                f"{identite}\n"
                "Aucun document interne autorisé ne correspond directement à cette question. "
                "Indique poliment en français que tu n'as pas trouvé l'information dans les documents autorisés pour ce service."
            )
            contenu_user = question
        else:
            blocs_contexte = "\n\n".join(
                [f"[Source : {c['filename']} | Service : {c['department']}]\n{c['text']}" for c in contextes]
            )
            prompt_systeme = (
                f"{identite}\n"
                "Règle absolue : réponds uniquement en français à partir des extraits documentaires fournis ci-dessous et cite le nom du fichier source."
            )
            contenu_user = f"Extraits documentaires autorisés :\n{blocs_contexte}\n\nQuestion : {question}"

        messages = [{"role": "system", "content": prompt_systeme}]
        if historique:
            for msg in historique[-4:]:
                messages.append({"role": msg["role"], "content": msg["content"]})
        messages.append({"role": "user", "content": contenu_user})

        resultat = self.llm.create_chat_completion(messages=messages, max_tokens=600, temperature=0.2)
        return resultat["choices"][0]["message"]["content"]
