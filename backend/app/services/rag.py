from openai import AsyncOpenAI

class EmbeddingClient:
    def __init__(self, api_key: str, base_url: str, model: str, dimension: int):
        self.client = AsyncOpenAI(api_key=api_key, base_url=base_url, timeout=20.0, max_retries=0)
        self.model = model
        self.dimension = dimension

    async def embed_query(self, text: str) -> list[float]:
        response = await self.client.embeddings.create(model=self.model, input=text)
        vector = response.data[0].embedding
        if len(vector) != self.dimension:
            raise RuntimeError(f"Expected {self.dimension} dimensions, got {len(vector)}")
        return vector

class RagService:
    def __init__(self, db, embeddings: EmbeddingClient):
        self.db = db
        self.embeddings = embeddings

    async def retrieve(self, *, query_text: str, model_name: str, exam: str, task_type: str, limit: int = 6) -> list[dict]:
        vector = await self.embeddings.embed_query(query_text)
        vector_literal = "[" + ",".join(f"{value:.8f}" for value in vector) + "]"
        rows = await self.db.fetch(
            """select id, content, metadata, document_title, source_url, rubric_version, score
               from public.match_knowledge_chunks($1,$2::extensions.vector,$3,$4,$5,$6)""",
            query_text, vector_literal, model_name, exam, task_type, limit,
        )
        return [dict(row) for row in rows]

def build_retrieval_query(exam: str, task_type: str, focus_dimension: str = "") -> str:
    return f"{exam} {task_type} {focus_dimension} speaking organization examples and actionable coaching"
