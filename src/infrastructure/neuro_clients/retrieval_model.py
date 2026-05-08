import json

from langchain_chroma import Chroma
from langchain_core.documents import Document

from src.config import config
from src.infrastructure.neuro_clients.gigachat_factory import create_gigachat_embeddings


class RetrievalModelClient:
    def __init__(self):
        self.vectorstore = None

    async def build_model(self, files: list):
        """Создает retrieval-модель для поиска по документам."""
        documents = []

        for file_content in files:
            json_data = json.loads(file_content)
            paths = json_data.get("paths", {})

            for path, methods in paths.items():
                for method, details in methods.items():
                    doc = Document(
                        page_content=json.dumps({
                            "path": path,
                            "method": method.upper(),
                            "parameters": details.get("parameters", []),
                            "description": details.get("description", "")},
                        ),
                        metadata={"path": path, "method": method.upper()}
                    )
                    documents.append(doc)

        self.vectorstore = Chroma.from_documents(
            documents,
            embedding=create_gigachat_embeddings(
                model="EmbeddingsGigaR",
                credentials=config.EMB_TOKEN
            )
        )

    async def get_model(self):
        """Возвращает инициализированную retrieval-модель."""
        if not self.vectorstore:
            raise NotImplementedError("Не вызван build_model()")
        return self.vectorstore.as_retriever(search_kwargs={"k": 5})
