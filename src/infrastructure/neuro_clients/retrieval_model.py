import json

from langchain_chroma import Chroma
from langchain_core.documents import Document

from src.config import config
from src.infrastructure.neuro_clients.gigachat_factory import create_gigachat_embeddings


class RetrievalModelClient:
    def __init__(self):
        self.vectorstore = None

    @staticmethod
    def _resolve_ref(json_data: dict, value):
        """Разворачивает локальные OpenAPI $ref, чтобы агент видел поля схемы."""
        if isinstance(value, dict):
            ref = value.get("$ref")
            if isinstance(ref, str) and ref.startswith("#/"):
                current = json_data
                for part in ref.lstrip("#/").split("/"):
                    current = current.get(part)
                    if current is None:
                        return value
                return RetrievalModelClient._resolve_ref(json_data, current)
            return {
                key: RetrievalModelClient._resolve_ref(json_data, nested_value)
                for key, nested_value in value.items()
            }
        if isinstance(value, list):
            return [RetrievalModelClient._resolve_ref(json_data, item) for item in value]
        return value

    @staticmethod
    def _operation_document(json_data: dict, path: str, method: str, details: dict) -> dict:
        request_body = RetrievalModelClient._resolve_ref(json_data, details.get("requestBody", {}))
        responses = RetrievalModelClient._resolve_ref(json_data, details.get("responses", {}))
        parameters = RetrievalModelClient._resolve_ref(json_data, details.get("parameters", []))
        return {
            "path": path,
            "method": method.upper(),
            "operation_id": details.get("operationId", ""),
            "summary": details.get("summary", ""),
            "description": details.get("description", ""),
            "parameters": parameters,
            "requestBody": request_body,
            "responses": responses,
        }

    async def build_model(self, files: list):
        """Создает retrieval-модель для поиска по документам."""
        documents = []

        for file_content in files:
            json_data = json.loads(file_content)
            paths = json_data.get("paths", {})

            for path, methods in paths.items():
                for method, details in methods.items():
                    operation_document = self._operation_document(json_data, path, method, details)
                    doc = Document(
                        page_content=json.dumps(
                            operation_document,
                            ensure_ascii=False,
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
        return self.vectorstore.as_retriever(search_kwargs={"k": 8})
