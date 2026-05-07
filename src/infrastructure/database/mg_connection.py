from pymongo.asynchronous.mongo_client import AsyncMongoClient

from src.config import config

client = AsyncMongoClient(config.MONGODB_DSN, serverSelectionTimeoutMS=5000)

db = client["iat"]
collection = db["tests"]
