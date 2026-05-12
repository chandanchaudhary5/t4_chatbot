from typing import Any, Optional


class VectorStore:
    def __init__(self, client, collection_name: str):
        self.collection = client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def upsert(self, ids: list[str], embeddings: list[list[float]],
               documents: list[str], metadatas: list[dict[str, Any]]) -> None:
        self.collection.upsert(
            ids=ids, embeddings=embeddings, documents=documents, metadatas=metadatas,
        )

    def delete_by_node(self, node_id: int, lang: str) -> None:
        self.collection.delete(where={"$and": [
            {"node_id": {"$eq": node_id}}, {"lang": {"$eq": lang}},
        ]})

    def query(self, embedding: list[float], top_k: int,
              where: Optional[dict[str, Any]]) -> list[dict[str, Any]]:
        result = self.collection.query(
            query_embeddings=[embedding],
            n_results=top_k,
            where=where,
        )
        # Chroma returns lists-of-lists keyed on query index 0.
        ids = result["ids"][0]
        docs = result["documents"][0]
        metas = result["metadatas"][0]
        dists = result["distances"][0]
        out = []
        for i, doc, meta, dist in zip(ids, docs, metas, dists):
            # cosine distance ∈ [0,2]; similarity = 1 - dist ∈ [-1,1]
            out.append({
                "id": i,
                "document": doc,
                "metadata": meta,
                "similarity": 1.0 - float(dist),
            })
        return out
