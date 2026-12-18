import os
import hashlib
from typing import List, Dict
from huggingface_hub import hf_hub_download
from llama_cpp import Llama

PERSONAS = {
    "executif": "Tu es l'Assistant Exécutif de SUNIA. Réponds en français de façon claire, structurée avec des puces concises.",
    "technique": "Tu es l'Architecte Technique de SUNIA. Réponds en français de façon précise, rigoureuse et structurée.",
    "conformite": "Tu es le Responsable Conformité et RH de SUNIA. Réponds en français de façon formelle et exacte.",
    "pedagogue": "Tu es le Formateur de SUNIA. Explique simplement et clairement en français étape par étape."
}

class LocalLLMEngine:
    def __init__(self):
        repo_id = os.getenv("LLM_REPO_ID", "Qwen/Qwen2.5-1.5B-Instruct-GGUF")
        filename = os.getenv("LLM_FILENAME", "qwen2.5-1.5b-instruct-q4_k_m.gguf")
        n_threads = os.cpu_count() or 4
        model_path = hf_hub_download(repo_id=repo_id, filename=filename)
        self.llm = Llama(
            model_path=model_path,
            n_ctx=1536,
            n_threads=n_threads,
            n_batch=256,
            verbose=False
        )
        self.cache = {}

    def generer_reponse(self, question: str, contextes: List[Dict], historique: List[Dict] = None, persona: str = "executif") -> str:
        cle_cache = hashlib.md5(f"{persona}:{question}:{len(contextes)}".encode()).hexdigest()
        if cle_cache in self.cache:
            return self.cache[cle_cache]

        identite = PERSONAS.get(persona, PERSONAS["executif"])
        if not contextes:
            prompt_systeme = f"{identite} Va droit au but en français."
            contenu_user = question
        else:
            blocs = "\n".join([f"[{c['filename']}] {c['text'][:600]}" for c in contextes])
            prompt_systeme = f"{identite} Synthétise les extraits ci-dessous en français et cite le fichier source."
            contenu_user = f"Extraits :\n{blocs}\n\nQuestion : {question}"

        messages = [{"role": "system", "content": prompt_systeme}, {"role": "user", "content": contenu_user}]
        resultat = self.llm.create_chat_completion(
            messages=messages,
            max_tokens=260,
            temperature=0.2,
            repeat_penalty=1.18
        )
        reponse = resultat["choices"][0]["message"]["content"]
        self.cache[cle_cache] = reponse
        return reponse
