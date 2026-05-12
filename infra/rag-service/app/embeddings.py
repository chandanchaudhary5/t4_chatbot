from typing import Optional
import httpx


class OllamaClient:
    def __init__(self, base_url: str, embedding_model: Optional[str] = None,
                 llm_model: Optional[str] = None,
                 embed_timeout: float = 300.0, chat_timeout: float = 300.0):
        self.base_url = base_url.rstrip("/")
        self.embedding_model = embedding_model
        self.llm_model = llm_model
        # Embeddings are fast; LLM chat on CPU can take minutes on cold start.
        self.embed_timeout = embed_timeout
        self.chat_timeout = chat_timeout

    async def embed_batch(self, inputs: list[str]) -> list[list[float]]:
        async with httpx.AsyncClient(timeout=self.embed_timeout) as c:
            r = await c.post(
                f"{self.base_url}/api/embed",
                json={"model": self.embedding_model, "input": inputs},
            )
            if r.status_code >= 500:
                raise RuntimeError(f"ollama embed failed: {r.status_code} {r.text}")
            r.raise_for_status()
            return r.json()["embeddings"]

    async def chat(self, system: str, user: str) -> str:
        async with httpx.AsyncClient(timeout=self.chat_timeout) as c:
            r = await c.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self.llm_model,
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                    "stream": False,
                },
            )
            if r.status_code >= 500:
                raise RuntimeError(f"ollama chat failed: {r.status_code} {r.text}")
            r.raise_for_status()
            return r.json()["message"]["content"]

    async def health(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5.0) as c:
                r = await c.get(f"{self.base_url}/api/tags")
                return r.status_code == 200
        except Exception:
            return False
