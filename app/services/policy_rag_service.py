import uuid

from sqlalchemy.orm import Session

from app.models.intelligence import KnowledgeChunk, KnowledgeDocument
from app.services.embedding_service import EmbeddingService


class PolicyRagService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.embeddings = EmbeddingService()

    def ingest_document(self, partner_id: str, title: str, source: str, content: str) -> str:
        document_id = str(uuid.uuid4())
        self.db.add(
            KnowledgeDocument(
                partner_id=partner_id,
                document_id=document_id,
                title=title,
                source=source,
                content=content,
            )
        )
        for index, chunk_text in enumerate(self._chunks(content)):
            self.db.add(
                KnowledgeChunk(
                    partner_id=partner_id,
                    document_id=document_id,
                    chunk_id=f"{document_id}:{index}",
                    text=chunk_text,
                    embedding=self.embeddings.embed(chunk_text),
                )
            )
        self.db.commit()
        return document_id

    def search(self, partner_id: str, query: str, limit: int = 5) -> list[dict]:
        query_embedding = self.embeddings.embed(query)
        chunks = self.db.query(KnowledgeChunk).filter(KnowledgeChunk.partner_id == partner_id).all()
        scored = [
            {
                "document_id": chunk.document_id,
                "chunk_id": chunk.chunk_id,
                "text": chunk.text,
                "score": self.embeddings.similarity(query_embedding, list(chunk.embedding)),
            }
            for chunk in chunks
        ]
        return sorted(scored, key=lambda item: item["score"], reverse=True)[:limit]

    def _chunks(self, content: str) -> list[str]:
        words = content.split()
        return [" ".join(words[index : index + 80]) for index in range(0, len(words), 80)] or [content]
