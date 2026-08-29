from pymongo.asynchronous.mongo_client import AsyncMongoClient

from src.config import config

client = AsyncMongoClient(config.mongodb_dsn, serverSelectionTimeoutMS=5000)

db = client[config.MONGODB_DATABASE]
collection = db["tests"]
