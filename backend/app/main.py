import os
import io
import sys
import json
from typing import List, Optional
from fastapi import FastAPI, UploadFile, File, Form, Depends, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from pypdf import PdfReader
from docx import Document

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from ai_engine.rag.vector_store import EnterpriseVectorStore
from ai_engine.inference.llm_engine import LocalLLMEngine
from database.db import (
    init_db, log_audit, enregistrer_document, lister_documents,
    supprimer_document_db, creer_conversation, lister_conversations,
    ajouter_message, obtenir_messages, obtenir_audit_logs
)

init_db()

app = FastAPI(
    title="SOLUTECH - Plateforme IA Privée Enterprise",
    description="Architecture RAG souveraine avec RBAC, gouvernance documentaire et audit.",
    version="2.5.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

vector_store = EnterpriseVectorStore(storage_path="database/qdrant_storage")
llm_engine = LocalLLMEngine()

UTILISATEURS_TEST = {
    "token-admin": {"username": "admin.solutech", "role": "Administrateur", "departments": ["all"]},
    "token-rh": {"username": "claire.rh", "role": "Ressources Humaines", "departments": ["general", "RH"]},
    "token-tech": {"username": "imane.dev", "role": "Ingénieur IT", "departments": ["general", "Technique"]},
    "token-com": {"username": "marc.ventes", "role": "Commercial", "departments": ["general", "Commercial"]},
}

def verifier_utilisateur(authorization: Optional[str] = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Jeton manquant.")
    token = authorization.replace("Bearer ", "").strip()
    utilisateur = UTILISATEURS_TEST.get(token)
    if not utilisateur:
        raise HTTPException(status_code=403, detail="Accès refusé.")
    return utilisateur

def extraire_texte_fichier(filename: str, contenu_bytes: bytes) -> str:
    nom = filename.lower()
    if nom.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(contenu_bytes))
        return "\n".join([page.extract_text() or "" for page in reader.pages])
    elif nom.endswith(".docx"):
        doc = Document(io.BytesIO(contenu_bytes))
        paragraphes = [p.text for p in doc.paragraphs if p.text.strip()]
        tableaux = []
        for table in doc.tables:
            for row in table.rows:
                tableaux.append(" | ".join([cell.text.strip() for cell in row.cells]))
        return "\n".join(paragraphes + tableaux)
    elif nom.endswith((".txt", ".md", ".csv")):
        return contenu_bytes.decode("utf-8", errors="ignore")
    else:
        raise HTTPException(status_code=400, detail="Format non supporté.")

class ChatRequest(BaseModel):
    question: str
    conversation_id: Optional[int] = None
    persona: str = "executif"
    target_filename: Optional[str] = "all"
    top_k: int = 4

@app.get("/")
def servir_interface():
    return FileResponse("frontend/app/index.html")

@app.get("/app.js")
def servir_js():
    return FileResponse("frontend/app/app.js", media_type="application/javascript")

@app.get("/api/v1/me")
def profil_utilisateur(user: dict = Depends(verifier_utilisateur)):
    log_audit(user["username"], "CONNEXION", f"Profil {user['role']}")
    return user

@app.get("/api/v1/documents")
def get_documents(user: dict = Depends(verifier_utilisateur)):
    return lister_documents(user["departments"])

@app.post("/api/v1/documents/upload")
async def uploader_document(
    file: UploadFile = File(...),
    department: str = Form("general"),
    user: dict = Depends(verifier_utilisateur)
):
    if "all" not in user["departments"] and department not in user["departments"]:
        log_audit(user["username"], "UPLOAD_REFUSE", f"{file.filename} -> {department}")
        raise HTTPException(status_code=403, detail=f"Droits insuffisants pour le service '{department}'.")

    contenu = await file.read()
    texte = extraire_texte_fichier(file.filename, contenu)
    if not texte.strip():
        raise HTTPException(status_code=400, detail="Document vide ou illisible.")

    nb_segments = vector_store.indexer_document(filename=file.filename, texte=texte, department=department)
    enregistrer_document(file.filename, department, nb_segments, user["username"])
    log_audit(user["username"], "DOCUMENT_INDEXE", f"{file.filename} ({department}, {nb_segments} segments)")

    return {"statut": "succès", "fichier": file.filename, "service_cible": department, "segments_indexes": nb_segments}

@app.delete("/api/v1/documents/{doc_id}")
def delete_document(doc_id: int, user: dict = Depends(verifier_utilisateur)):
    doc_info = supprimer_document_db(doc_id)
    if not doc_info:
        raise HTTPException(status_code=404, detail="Document introuvable.")
    if "all" not in user["departments"] and doc_info["department"] not in user["departments"]:
        raise HTTPException(status_code=403, detail="Suppression non autorisée pour ce service.")
    
    vector_store.supprimer_document(doc_info["filename"])
    log_audit(user["username"], "DOCUMENT_SUPPRIME", f"{doc_info['filename']} ({doc_info['department']})")
    return {"statut": "supprimé", "fichier": doc_info["filename"]}

@app.get("/api/v1/conversations")
def get_conversations(user: dict = Depends(verifier_utilisateur)):
    return lister_conversations(user["username"])

@app.get("/api/v1/conversations/{conv_id}/messages")
def get_conversation_messages(conv_id: int, user: dict = Depends(verifier_utilisateur)):
    return obtenir_messages(conv_id)

@app.get("/api/v1/admin/audit")
def get_audit(user: dict = Depends(verifier_utilisateur)):
    if "all" not in user["departments"]:
        raise HTTPException(status_code=403, detail="Réservé aux administrateurs.")
    return obtenir_audit_logs(40)

@app.post("/api/v1/chat")
def poser_question(requete: ChatRequest, user: dict = Depends(verifier_utilisateur)):
    conv_id = requete.conversation_id
    if not conv_id:
        conv_id = creer_conversation(user["username"], requete.question)

    historique_db = obtenir_messages(conv_id)
    ajouter_message(conv_id, "user", requete.question)

    passages = vector_store.rechercher(
        question=requete.question,
        allowed_departments=user["departments"],
        target_filename=requete.target_filename,
        top_k=requete.top_k
    )

    reponse_ia = llm_engine.generer_reponse(
        question=requete.question,
        contextes=passages,
        historique=historique_db,
        persona=requete.persona
    )

    sources_formatees = [
        {
            "filename": p["filename"],
            "department": p["department"],
            "score": p["score"],
            "extrait": p["text"]
        }
        for p in passages
    ]

    ajouter_message(conv_id, "assistant", reponse_ia, json.dumps(sources_formatees))
    log_audit(user["username"], "REQUETE_IA", f"Conv #{conv_id} ({requete.persona}) : {requete.question[:50]}")

    return {
        "conversation_id": conv_id,
        "utilisateur": user["username"],
        "reponse": reponse_ia,
        "sources": sources_formatees
    }
