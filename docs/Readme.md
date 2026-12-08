Architecture technique de votre plateforme **SOLUTECH AI v2.0** telle qu'elle fonctionne actuellement sur votre machine.

---

1. Quel mode et quel modèle utilisez-vous pour l'IA actuellement ?

* **Le mode de fonctionnement :** Vous utilisez le mode **RAG (Retrieval-Augmented Generation / Génération Augmentée par Récupération)** en exécution **100 % locale (On-Premise / Hors-ligne)****. L'IA ne s'entraîne pas en modifiant ses poids ; elle consulte dynamiquement vos documents internes avant de rédiger sa réponse.**
* **Le modèle de génération (LLM) :** **`Qwen2.5-0.5B-Instruct`** (au format compressé **GGUF Q4\_K\_M****). C'est un modèle léger à 500 millions de paramètres exécuté directement sur le processeur (CPU) de votre PC via la bibliothèque ****`llama-cpp-python`****.**
* **Le modèle de recherche sémantique (Embedding) :** **`paraphrase-multilingual-MiniLM-L12-v2`** (via **Sentence-Transformers****). C'est lui qui comprend le sens des phrases en français et permet de retrouver les bons paragraphes.**

---

2. Quelles technologies composent votre stack complète ?


| Couche                             | Technologies utilisées                                                | Rôle précis dans votre application                                                                                                                      |
| ---------------------------------- | ---------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Frontend (Interface)**           | **HTML5, CSS3 (Dark UI) et JavaScript Vanilla**(`index.html`+`app.js`) | Gère l'écran de connexion par profil, le sélecteur de personas, l'import de fichiers, l'affichage des sources vérifiées et le journal d'audit.       |
| **Backend (API & Sécurité)**     | **Python 3.12 + FastAPI + Uvicorn + Pydantic**(`backend/app/main.py`)  | Expose les routes sécurisées (`/api/v1/...`), vérifie les jetons d'accès par service (RBAC) et extrait le texte des fichiers (`pypdf`,`python-docx`). |
| **Base de Données Vectorielle**   | **Qdrant**(mode local persistant dans`database/qdrant_storage/`)       | Stocke les empreintes mathématiques (vecteurs à 384 dimensions) de vos documents et effectue les recherches de similarité sémantique.                 |
| **Base de Données Relationnelle** | **SQLite**(`database/db.py`->`solutech_enterprise.db`)                 | Sauvegarde l'historique des conversations, les messages, le catalogue des documents indexés et le**journal d'audit sécurité**.                         |

---

3. Comment l'IA réfléchit et traite vos données (Étape par étape)

Votre système traite l'information en **deux phases distinctes** :

Phase A : L'ingestion (Quand vous importez un document)

1. **Extraction :** Le backend lit le fichier (PDF, Word, TXT, CSV) et récupère le texte brut (y compris les tableaux).
2. **Découpage (Chunking) :** Le texte est découpé en segments de **600 caractères** avec un chevauchement (*overlap***) de ****100 caractères** pour éviter de couper une idée en deux.
3. **Vectorisation :** Le modèle d'embedding traduit chaque segment en une liste de **384 nombres** représentant son sens mathématique.
4. **Indexation sécurisée :** Les vecteurs sont enregistrés dans **Qdrant** avec l'étiquette du service autorisé (`general`, `Technique`, `RH`, `Commercial`), tandis que les métadonnées sont inscrites dans **SQLite****.**

Phase B : La réflexion et la réponse (Quand vous posez une question)

1. **Vérification des droits (RBAC) :** Le backend identifie votre profil et liste les services auxquels vous avez accès.
2. **Recherche sémantique :** Votre question est transformée en vecteur de 384 nombres. **Qdrant** calcule la distance mathématique (similarité cosinus) entre votre question et tous les segments autorisés, puis sélectionne les **4 passages les plus pertinents** (avec un score en pourcentage).
3. **Assemblage du contexte et du Persona :** Le moteur assemble un prompt structuré contenant :
   * **L'identité du ****Persona** choisi (Exécutif, Technique, Conformité ou Pédagogue).
   * **Les ****4 extraits documentaires** trouvés dans Qdrant.
   * **Les ****4 derniers messages** de votre conversation (pour garder le fil).
   * **Votre question actuelle.**
4. **Génération contrôlée :** Le modèle **Qwen 2.5** lit cet ensemble et génère une réponse mot par mot en français, avec une température basse (`0.2`) pour éviter toute invention (hallucination) et forcer la citation des sources.
