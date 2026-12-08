import os
import uuid
from typing import List, Dict, Optional
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue
from sentence_transformers import SentenceTransformer

class EnterpriseVectorStore:
    def __init__(self, storage_path: str = "database/qdrant_storage"):
        qdrant_url = os.getenv("QDRANT_URL")
        if qdrant_url:
            print(f"Connexion au serveur Qdrant Docker : {qdrant_url}")
            self.client = QdrantClient(url=qdrant_url)
        else:
            os.makedirs(storage_path, exist_ok=True)
            print(f"Utilisation de Qdrant en mode local : {storage_path}")
            self.client = QdrantClient(path=storage_path)

        self.collection_name = "solutech_docs"
        self.encoder = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")
        self.vector_size = 384

        collections = [c.name for c in self.client.get_collections().collections]
        if self.collection_name not in collections:
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(size=self.vector_size, distance=Distance.COSINE),
            )

    def decouper_texte(self, texte: str, taille: int = 600, overlap: int = 100) -> List[str]:
        chunks = []
        debut = 0
        while debut < len(texte):
            fin = debut + taille
            morceau = texte[debut:fin].strip()
            if morceau:
                chunks.append(morceau)
            debut += (taille - overlap)
        return chunks

    def indexer_document(self, filename: str, texte: str, department: str = "general") -> int:
        self.supprimer_document(filename)
        chunks = self.decouper_texte(texte)
        if not chunks:
            return 0
        vecteurs = self.encoder.encode(chunks).tolist()
        points = []
        for idx, (chunk, vecteur) in enumerate(zip(chunks, vecteurs)):
            points.append(
                PointStruct(
                    id=str(uuid.uuid4()),
                    vector=vecteur,
                    payload={
                        "filename": filename,
                        "department": department,
                        "chunk_index": idx,
                        "text": chunk
                    }
                )
            )
        self.client.upsert(collection_name=self.collection_name, points=points)
        return len(points)

    def supprimer_document(self, filename: str):
        self.client.delete(
            collection_name=self.collection_name,
            points_selector=Filter(
                must=[FieldCondition(key="filename", match=MatchValue(value=filename))]
            )
        )

    def rechercher(self, question: str, allowed_departments: List[str], target_filename: Optional[str] = None, top_k: int = 4) -> List[Dict]:
        vecteur_question = self.encoder.encode(question).tolist()
        query_filter = None
        if target_filename and target_filename != "all":
            query_filter = Filter(
                must=[FieldCondition(key="filename", match=MatchValue(value=target_filename))]
            )

        resultats = self.client.query_points(
            collection_name=self.collection_name,
            query=vecteur_question,
            query_filter=query_filter,
            limit=top_k * 2
        ).points

        passages_autorises = []
        for hit in resultats:
            payload = hit.payload
            if payload.get("department") in allowed_departments or "all" in allowed_departments:
                passages_autorises.append({
                    "score": round(hit.score, 3),
                    "filename": payload.get("filename"),
                    "department": payload.get("department"),
                    "text": payload.get("text")
                })
            if len(passages_autorises) >= top_k:
                break
        return passages_autorises
