from importlib.resources import path
import pathlib

from langchain_gigachat import GigaChat
from src.config import config
from langchain_chroma import Chroma
from langchain_gigachat.embeddings.gigachat import GigaChatEmbeddings
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveJsonSplitter

import json
import requests

_path = pathlib.Path(__file__).parent.absolute()
with open(str(_path.as_posix())  + "/specification.json", "r", encoding="utf-8") as file:
    content = file.read()

json_data = json.loads(content)
paths = json_data.get("paths", {})

documents = []

for path, methods in paths.items():
    for method, details in methods.items():
        doc = Document(
            page_content=json.dumps({
                "path": path,
                "method": method.upper(),
                "parameters": details.get("parameters", []),
                "description": details.get("description", "")},
                ), 
            metadata={"path": path, "method": method. upper()})
        documents.append(doc)

vectorstore = Chroma.from_documents(
    documents,
    embedding=GigaChatEmbeddings(
        credentials=config.GIGA_TOKEN
    ),
)

class RetrievalModelClient:
    def __init__(self):
        self.model = vectorstore.as_retriever(
            search_kwargs={
                "k": 5
            }
        )

retriever = RetrievalModelClient().model



