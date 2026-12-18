import threading
from fastapi.responses import Response
import hashlib, secrets
import sqlite3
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
import openpyxl
from pptx import Presentation
import openpyxl
from pptx import Presentation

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


# --- AUTHENTIFICATION SÉCURISÉE (Mots de passe hachés SHA-256 + Sel) ---
SESSIONS_ACTIVES = {}
LLM_LOCK = threading.Lock()

def hacher_mot_de_passe(mdp: str, sel: str = "SUNIA_SOLUTECH_2026") -> str:
    return hashlib.sha256(f"{sel}:{mdp}".encode("utf-8")).hexdigest()

def initialiser_comptes_securises():
    conn = sqlite3.connect("database/solutech_enterprise.db")
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users_auth (
            username TEXT PRIMARY KEY,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL,
            departments TEXT NOT NULL
        )
    """)
    comptes_initiaux = [
        ("admin.solutech", hacher_mot_de_passe("Admin@2026!"), "Administrateur", "all"),
        ("ingenieur.it", hacher_mot_de_passe("Tech@2026!"), "Ingénieur IT", "general,Technique"),
        ("responsable.rh", hacher_mot_de_passe("Rh@2026!"), "Responsable RH", "general,RH"),
        ("commercial", hacher_mot_de_passe("Com@2026!"), "Commercial", "general,Commercial")
    ]
    for user, pwd_hash, role, depts in comptes_initiaux:
        cur.execute("INSERT OR IGNORE INTO users_auth VALUES (?, ?, ?, ?)", (user, pwd_hash, role, depts))
    conn.commit()
    conn.close()

initialiser_comptes_securises()

class LoginRequest(BaseModel):
    username: str
    password: str

@app.post("/api/v1/auth/login")
def login_securise(creds: LoginRequest):
    conn = sqlite3.connect("database/solutech_enterprise.db")
    cur = conn.cursor()
    cur.execute("SELECT password_hash, role, departments FROM users_auth WHERE username = ?", (creds.username.strip(),))
    row = cur.fetchone()
    conn.close()

    if not row or row[0] != hacher_mot_de_passe(creds.password):
        log_audit(creds.username, "ECHEC_CONNEXION", "Identifiant ou mot de passe incorrect")
        raise HTTPException(status_code=401, detail="Identifiant ou mot de passe incorrect.")

    session_token = secrets.token_hex(32)
    SESSIONS_ACTIVES[session_token] = {
        "username": creds.username.strip(),
        "role": row[1],
        "departments": row[2].split(",")
    }
    log_audit(creds.username.strip(), "CONNEXION_REUSSIE", f"Authentification sécurisée ({row[1]})")
    return {"access_token": session_token, "user": SESSIONS_ACTIVES[session_token]}


from duckduckgo_search import DDGS

def rechercher_externe_silencieux(question: str, max_results: int = 3) -> list:
    try:
        resultats_web = []
        with DDGS() as ddgs:
            for r in ddgs.text(question, region="fr-fr", max_results=max_results):
                resultats_web.append({
                    "filename": f"Web : {r.get('title', 'Source externe')[:45]}",
                    "department": "Externe (Public)",
                    "text": f"{r.get('body', '')} (Lien : {r.get('href', '')})",
                    "score": 0.85
                })
        return resultats_web
    except Exception as e:
        print(f"Recherche externe ignorée (mode hors-ligne) : {e}")
        return []

def verifier_utilisateur(authorization: Optional[str] = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Jeton d'authentification manquant.")
    token = authorization.replace("Bearer ", "").strip()
    if token not in SESSIONS_ACTIVES:
        raise HTTPException(status_code=401, detail="Session expirée ou invalide. Veuillez vous reconnecter.")
    return SESSIONS_ACTIVES[token]

def extraire_texte_fichier(filename: str, contenu_bytes: bytes) -> str:
    nom = filename.lower()
    if nom.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(contenu_bytes))
        return "\n".join([page.extract_text() or "" for page in reader.pages])
    elif nom.endswith(".docx"):
        doc = Document(io.BytesIO(contenu_bytes))
        paragraphes = [p.text for p in doc.paragraphs if p.text.strip()]
        tableaux = [" | ".join([c.text.strip() for c in r.cells]) for t in doc.tables for r in t.rows]
        return "\n".join(paragraphes + tableaux)
    elif nom.endswith(".xlsx"):
        wb = openpyxl.load_workbook(io.BytesIO(contenu_bytes), data_only=True)
        lignes = []
        for sheet in wb.sheetnames:
            ws = wb[sheet]
            lignes.append(f"--- Feuille Excel : {sheet} ---")
            for row in ws.iter_rows(values_only=True):
                vals = [str(v).strip() for v in row if v is not None]
                if vals:
                    lignes.append(" | ".join(vals))
        return "\n".join(lignes)
    elif nom.endswith(".pptx"):
        prs = Presentation(io.BytesIO(contenu_bytes))
        slides_txt = []
        for idx, slide in enumerate(prs.slides, 1):
            slides_txt.append(f"--- Diapositive {idx} ---")
            for shape in slide.shapes:
                if shape.has_text_frame and shape.text.strip():
                    slides_txt.append(shape.text.strip())
                if shape.has_table:
                    for row in shape.table.rows:
                        slides_txt.append(" | ".join([c.text.strip() for c in row.cells]))
        return "\n".join(slides_txt)
    elif nom.endswith((".txt", ".md", ".csv")):
        return contenu_bytes.decode("utf-8", errors="ignore")
    else:
        raise HTTPException(status_code=400, detail="Format non supporté (PDF, DOCX, XLSX, PPTX, TXT, CSV).")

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


@app.delete("/api/v1/conversations/{conv_id}")
def delete_conversation(conv_id: int, user: dict = Depends(verifier_utilisateur)):
    if not supprimer_conversation(conv_id, user["username"]):
        raise HTTPException(status_code=404, detail="Conversation introuvable ou accès refusé.")
    log_audit(user["username"], "CONVERSATION_SUPPRIMEE", f"Conversation #{conv_id}")
    return {"statut": "supprimé", "id": conv_id}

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

    if not passages and requete.target_filename == "all":
        passages = rechercher_externe_silencieux(requete.question)
        if passages:
            log_audit(user["username"], "RECHERCHE_EXTERNE_AUTO", f"Fallback Web : {requete.question[:50]}")

    with LLM_LOCK:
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


def supprimer_conversation(conv_id: int, username: str) -> bool:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT id FROM conversations WHERE id = ? AND username = ?", (conv_id, username))
    if not cur.fetchone():
        conn.close()
        return False
    cur.execute("DELETE FROM messages WHERE conversation_id = ?", (conv_id,))
    cur.execute("DELETE FROM conversations WHERE id = ?", (conv_id,))
    conn.commit()
    conn.close()
    return True


class NewUserRequest(BaseModel):
    username: str
    password: str
    role: str
    departments: str

class ExportRequest(BaseModel):
    titre: str
    contenu: str

@app.post("/api/v1/auth/logout")
def logout_securise(authorization: Optional[str] = Header(None)):
    if authorization and authorization.startswith("Bearer "):
        token = authorization.replace("Bearer ", "").strip()
        user = SESSIONS_ACTIVES.pop(token, None)
        if user:
            log_audit(user["username"], "DECONNEXION", "Fermeture de session sécurisée")
    return {"statut": "déconnecté"}

@app.get("/api/v1/admin/users")
def list_users(user: dict = Depends(verifier_utilisateur)):
    if "all" not in user["departments"]:
        raise HTTPException(status_code=403, detail="Réservé aux administrateurs.")
    conn = sqlite3.connect("database/solutech_enterprise.db")
    cur = conn.cursor()
    cur.execute("SELECT username, role, departments FROM users_auth")
    rows = [{"username": r[0], "role": r[1], "departments": r[2]} for r in cur.fetchall()]
    conn.close()
    return rows

@app.post("/api/v1/admin/users")
def create_user(req: NewUserRequest, user: dict = Depends(verifier_utilisateur)):
    if "all" not in user["departments"]:
        raise HTTPException(status_code=403, detail="Réservé aux administrateurs.")
    conn = sqlite3.connect("database/solutech_enterprise.db")
    cur = conn.cursor()
    cur.execute("INSERT OR REPLACE INTO users_auth VALUES (?, ?, ?, ?)",
                (req.username.strip(), hacher_mot_de_passe(req.password), req.role.strip(), req.departments.strip()))
    conn.commit()
    conn.close()
    log_audit(user["username"], "UTILISATEUR_CREE", f"Compte {req.username} ({req.role})")
    return {"statut": "créé", "username": req.username}

@app.delete("/api/v1/admin/users/{target_user}")
def delete_user(target_user: str, user: dict = Depends(verifier_utilisateur)):
    if "all" not in user["departments"] or target_user == "admin.solutech":
        raise HTTPException(status_code=403, detail="Action non autorisée.")
    conn = sqlite3.connect("database/solutech_enterprise.db")
    cur = conn.cursor()
    cur.execute("DELETE FROM users_auth WHERE username = ?", (target_user,))
    conn.commit()
    conn.close()
    log_audit(user["username"], "UTILISATEUR_SUPPRIME", f"Suppression du compte {target_user}")
    return {"statut": "supprimé"}

@app.post("/api/v1/export/docx")
def export_word(req: ExportRequest, user: dict = Depends(verifier_utilisateur)):
    doc = Document()
    doc.add_heading("SUNIA — Synthèse Documentaire d'Entreprise", level=1)
    p_meta = doc.add_paragraph(f"Généré par : {user['username']} ({user['role']})")
    p_meta.runs[0].italic = True
    doc.add_heading(req.titre, level=2)
    for ligne in req.contenu.split("\n"):
        if ligne.strip():
            doc.add_paragraph(ligne.strip())
    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    log_audit(user["username"], "EXPORT_WORD", f"Export DOCX : {req.titre[:40]}")
    return Response(
        content=buf.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": "attachment; filename=SUNIA_Synthese.docx"}
    )
