from google import genai
from google.genai import types

from app.core.exceptions.errors import LLMUnavailableError

EMBEDDING_DIM = 768


class EmbeddingClient:
    def __init__(self, api_key: str) -> None:
        self.api_key = api_key

    async def embed_query(self, text: str) -> list[float]:
        return await self._embed(text, task_type="RETRIEVAL_QUERY")

    async def embed_document(self, title: str, content: str) -> list[float]:
        return await self._embed(content, task_type="RETRIEVAL_DOCUMENT", title=title)

    async def _embed(self, text: str, **options) -> list[float]:
        try:
            client = genai.Client(api_key=self.api_key)
            response = await client.aio.models.embed_content(
                model="gemini-embedding-001",
                contents=text,
                config=types.EmbedContentConfig(
                    output_dimensionality=EMBEDDING_DIM, **options
                ),
            )
        except Exception as exc:
            raise LLMUnavailableError(str(exc)) from exc
        return response.embeddings[0].values