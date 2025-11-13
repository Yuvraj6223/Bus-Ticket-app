from passlib.context import CryptContext
from jose import jwt, JWTError
import time
import asyncio
from app.db import get_redis
import os

SECRET_KEY = "CHANGE_THIS_SECRET"  # if production, replace with env var
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_SECONDS = 60*60*24  # 24h

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str):
    return pwd_context.hash(password)

def verify_password(plain, hashed):
    return pwd_context.verify(plain, hashed)

def create_access_token(data: dict, expires_delta: int = ACCESS_TOKEN_EXPIRE_SECONDS):
    to_encode = data.copy()
    to_encode.update({"exp": int(time.time()) + expires_delta})
    encoded = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded

async def send_otp(phone_or_email: str):
    """
    Simulate sending OTP. Stores OTP in redis for 5 minutes.
    In reality integrate SMS provider.
    """
    import random
    otp = f"{random.randint(100000,999999)}"
    r = await get_redis()
    await r.set(f"otp:{phone_or_email}", otp, ex=300)
    # In dev: print OTP to console so user can use it
    print(f"OTP for {phone_or_email}: {otp}")
    return otp

async def verify_otp(phone_or_email: str, otp: str):
    r = await get_redis()
    stored = await r.get(f"otp:{phone_or_email}")
    if stored and stored == otp:
        await r.delete(f"otp:{phone_or_email}")
        return True
    return False
