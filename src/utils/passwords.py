from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"])


def get_password_hash(password: str) -> str:
    print(password)
    hashed = pwd_context.hash(password)
    print(hashed)
    return hashed


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)