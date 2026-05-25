import time

from sqlalchemy import BigInteger, Column, ForeignKey, Integer, JSON, String, Text

from src.infrastructure.database.pg_connection import Base


class Users(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String, nullable=False)
    email = Column(String, nullable=False, unique=True)
    hashed_password = Column(String, nullable=False)
    role = Column(String, nullable=False, default="user")
    created_at = Column(BigInteger, default=int(time.time()), nullable=False)
    updated_at = Column(BigInteger, default=int(time.time()), onupdate=int(time.time()), nullable=False)


class Files(Base):
    __tablename__ = "files"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    filename = Column(String, nullable=False)
    file_key = Column(String, nullable=False, unique=True)
    file_url = Column(String, nullable=False)
    giga_file_id = Column(String, nullable=False)
    created_at = Column(BigInteger, default=int(time.time()), nullable=False)


class Workspaces(Base):
    __tablename__ = "workspaces"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, unique=True)
    base_url = Column(String, nullable=False, default="")
    headers = Column(JSON, nullable=False, default=dict)
    created_at = Column(BigInteger, default=lambda: int(time.time()), nullable=False)
    updated_at = Column(BigInteger, default=lambda: int(time.time()), onupdate=lambda: int(time.time()), nullable=False)


class Tests(Base):
    __tablename__ = "tests"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    mongo_id = Column(String, nullable=False)
    test_type = Column(String, nullable=False)
    created_at = Column(BigInteger, default=int(time.time()), nullable=False)


class AccessRequests(Base):
    __tablename__ = "access_requests"
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    company = Column(String, nullable=True)
    email = Column(String, nullable=False)
    phone = Column(String, nullable=False)
    format = Column(String, nullable=False)
    comment = Column(Text, nullable=True)
    status = Column(String, nullable=False, default="Новая")
    admin_comment = Column(Text, nullable=True)
    created_at = Column(BigInteger, default=lambda: int(time.time()), nullable=False)
    updated_at = Column(BigInteger, default=lambda: int(time.time()), onupdate=lambda: int(time.time()), nullable=False)
