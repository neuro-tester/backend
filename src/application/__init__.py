"""
Слой application.

Здесь находятся orchestration use-case'ов и контракты прикладного уровня.
Этот слой не должен импортировать FastAPI, SQLAlchemy, S3-клиенты,
Mongo-клиенты или конкретные реализации LLM-клиентов. Эти детали относятся
к слоям presentation и infrastructure.
"""
