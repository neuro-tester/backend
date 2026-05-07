import time

from sqlalchemy import Column, Integer, String, ForeignKey, BigInteger

from src.infrastructure.database.pg_connection import Base


class Users(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String, nullable=False)
    email = Column(String, nullable=False, unique=True)
    hashed_password = Column(String, nullable=False)
    created_at = Column(BigInteger, default=int(time.time()), nullable=False)
    updated_at = Column(BigInteger, default=int(time.time()), onupdate=int(time.time()), nullable=False)


class Files(Base):
    __tablename__ = "files"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    filename = Column(String, nullable=False, unique=True)
    file_url = Column(String, nullable=False)
    giga_file_id = Column(String, nullable=False)
    created_at = Column(BigInteger, default=int(time.time()), nullable=False)


class Tests(Base):
    __tablename__ = "tests"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    mongo_id = Column(String, nullable=False)
    test_type = Column(String, nullable=False)
    created_at = Column(BigInteger, default=int(time.time()), nullable=False)
