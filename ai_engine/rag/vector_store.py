import os
import uuid
from typing import List, Dict
from fastembed import TextEmbedding
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct

class LocalVectorStore:
    def __init__(self, storage_path: str = "database/qdrant_storage"):
        os.makedirs(storage_path, exist_ok=True)
        print(f"Initialisation Qdrant léger + FastEmbed ONNX : {storage_path}")
        self.client = QdrantClient(path=storage_path)
        self.collection_name = "solutech_docs"
        # Modèle ONNX léger (~120 Mo au lieu de 2.5 Go avec PyTorch)
        self.embedder = TextEmbedding(model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
        self.vector_size = 384

        collections = [c.name for c in self.client.get_collections().collections]
        if self.collection_name not in collections:
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(size=self.vector_size, distance=Distance.COSINE),
            )

    def decouper_texte(self, texte: str, taille_bloc: int = 500, chevauchement: int = 80) -> List[str]:
        mots = texte.split()
        blocs = []
        i = 0
        while i < len(mots):
            bloc = " ".join(mots[i:i + taille_bloc])
            if bloc.strip():
                blocs.append(bloc)
            i += taille_bloc - chevauchement
        return blocs

    def indexer_document(self, filename: str, texte: str, department: str = "general") -> int:
        blocs = self.decouper_texte(texte)
        if not blocs:
            return 0
        vecteurs = list(self.embedder.embed(blocs))
        points = [
            PointStruct(
                id=str(uuid.uuid4()),
                vector=vec.tolist(),
                payload={"filename": filename, "department": department, "text": bloc}
            )
            for bloc, vec in zip(blocs, vecteurs)
        ]
        self.client.upsert(collection_name=self.collection_name, points=points)
        return len(points)

    def supprimer_document(self, filename: str):
        from qdrant_client.models import Filter, FieldCondition, MatchValue
        self.client.delete(
            collection_name=self.collection_name,
            points_selector=Filter(
                must=[FieldCondition(key="filename", match=MatchValue(value=filename))]
            )
        )

    def rechercher(self, question: str, allowed_departments: List[str], target_filename: str = "all", top_k: int = 3) -> List[Dict]:
        vecteur_q = list(self.embedder.embed([question]))[0].tolist()
        resultats = self.client.query_points(
            collection_name=self.collection_name,
            query=vecteur_q,
            limit=top_k * 3
        ).points

        passages = []
        for hit in resultats:
            payload = hit.payload or {}
            dept_ok = (payload.get("department") in allowed_departments or "all" in allowed_departments)
            file_ok = (target_filename == "all" or payload.get("filename") == target_filename)
            if hit.score >= 0.35 and dept_ok and file_ok:
                passages.append({
                    "filename": payload.get("filename", "Inconnu"),
                    "department": payload.get("department", "general"),
                    "text": payload.get("text", ""),
                    "score": round(float(hit.score), 3)
                })
                if len(passages) >= top_k:
                    break
        return passages

EnterpriseVectorStore = LocalVectorStore
