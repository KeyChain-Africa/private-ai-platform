# SOLUTECH — Plateforme d'Intelligence Artificielle Privée d'Entreprise

**Plateforme IA souveraine, centralisée et multi-utilisateurs hébergée sur l'infrastructure interne de l'entreprise.**

---

## 📋 Présentation du projet

L'objectif de ce projet est de concevoir et déployer un assistant d'intelligence artificielle privé à destination des collaborateurs de **SOLUTECH** (100+ utilisateurs simultanés), accessible depuis Windows, Linux et macOS via le réseau interne ou un VPN sécurisé.

Contrairement aux solutions cloud publiques, **aucune donnée, aucun document ni aucune conversation ne quitte les serveurs de l'entreprise**.

### Principes clés de l'architecture

* **Inférence 100 % locale :** Exécution de modèles open-weight (Qwen, Mistral, Llama) directement sur le matériel de l'entreprise.
* **Architecture RAG (Retrieval-Augmented Generation) :** Plutôt que de réentraîner un modèle, l'IA interroge dynamiquement les bases documentaires internes autorisées (PDF, DOCX, TXT, CSV, XLSX) et cite ses sources.
* **Sécurité et contrôle d'accès (RBAC) :** Vérification stricte des permissions par rôle et par service avant toute recherche documentaire ou génération de réponse.
* **Architecture modulaire et évolutive :** Séparation claire entre l'interface utilisateur, l'API backend, le moteur d'inférence IA et le stockage des données.

---

## 🗂️ Structure du dépôt

```text
private-ai-platform/
├── frontend/          # Application web client (React / Next.js / TypeScript)
├── backend/           # API REST, authentification, gestion des droits et quotas (FastAPI)
├── ai_engine/         # Orchestration IA, inférence locale, embeddings et pipeline RAG
├── data/              # Échantillons de test et jeux d'évaluation (aucune donnée sensible)
├── database/          # Schémas relationnels et migrations (PostgreSQL)
├── infrastructure/    # Déploiement Docker, reverse proxy, supervision et sauvegardes
├── scripts/           # Scripts d'installation, de maintenance et de tests
├── docs/              # Dossier de conception, cahier des charges et documentation API
└── demo_app.py        # Prototype fonctionnel (Preuve de concept locale avec RAG)
```

---

## 🚀 Lancer le prototype de démonstration (Preuve de Concept)

Un prototype autonome (`demo_app.py`) est inclus dans ce dépôt pour démontrer l'inférence locale hors-ligne et l'analyse de documents internes.

### 1. Prérequis

* **Python 3.10+** installé sur la machine
* Environ **2 Go d'espace disque disponible** (pour le modèle IA local)
* **8 Go de RAM** minimum recommandés

### 2. Installation de l'environnement

Clonez le dépôt et placez-vous dans le répertoire du projet :

```bash
git clone https://github.com
cd private-ai-platform
```

Créez et activez un environnement virtuel Python :

```bash
python3 -m venv venv
source venv/bin/activate
```

*(Sous Windows PowerShell : `.\venv\Scripts\Activate.ps1`)*

Installez les dépendances nécessaires au prototype :

```bash
pip install gradio pypdf huggingface_hub llama-cpp-python
```

### 3. Démarrage de l'application

Lancez le serveur local :

```bash
python demo_app.py
```

*(Lors du tout premier lancement, le modèle quantifié `Qwen2.5-0.5B-Instruct-GGUF` (~490 Mo) est téléchargé automatiquement en cache local. Les démarrages suivants sont instantanés et fonctionnent sans connexion Internet).*

### 4. Utilisation

1. Ouvrez votre navigateur à l'adresse : **`http://127.0.0.1:7860`**
2. Dans le panneau de gauche, importez un document interne (`.pdf`, `.txt`, `.md` ou `.csv`).
3. Posez vos questions dans l'interface de discussion : l'assistant analyse le contenu du document et génère une réponse contextualisée en local.

---

## Architecture cible de production (Roadmap)

Le passage du prototype à la plateforme d'entreprise complète (100+ utilisateurs) repose sur la pile technologique suivante :


| Couche                              | Technologies retenues                                               |
| :---------------------------------- | :------------------------------------------------------------------ |
| **Interface Web (Frontend)**        | React, Next.js, TypeScript (PWA multi-plateforme)                   |
| **API & Logique Métier (Backend)** | Python, FastAPI, Pydantic, SQLAlchemy                               |
| **Moteur IA & RAG**                 | vLLM (production), Qdrant (base vectorielle), Sentence Transformers |
| **Bases de données & Stockage**    | PostgreSQL, MinIO (stockage objet S3), Redis & Celery               |
| **Sécurité & Réseau**            | Keycloak (SSO / OIDC / MFA), Traefik (HTTPS), VPN                   |
| **Supervision**                     | Prometheus, Grafana, Loki                                           |

---

## 📌 Statut actuel du projet

* [X]  **Phase 0 :** Rédaction du Dossier de Conception et de Réalisation (v1.0)
* [X]  **Phase 0 :** Initialisation de l'architecture du dépôt Git
* [X]  **Phase 0 :** Développement et validation du prototype fonctionnel local (`demo_app.py`)
* [ ]  **Phase 1 (En cours) :** Audit matériel du serveur de l'entreprise et cadrage réseau/sécurité
* [ ]  **Phase 2 :** Déploiement de l'environnement de développement et benchmarks des modèles LLM

LIEN GIHUB :  https://github.com/KeyChain-Africa/private-ai-platform/
