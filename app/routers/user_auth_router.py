# app/routers/user_auth_router.py
from fastapi import APIRouter, Request, Form, Depends
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.db import SessionLocal
from app.models import User
import redis, random, hashlib
from datetime import datetime
import re

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")

# Redis connection (OTP store)
r = redis.StrictRedis(host="localhost", port=6379, decode_responses=True)

# OTP configs
OTP_EXPIRY = 120  # seconds
RATE_LIMIT_SECONDS = 60  # seconds


# ---------- DB dependency ----------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------- Utils ----------
def hash_otp(otp: str) -> str:
    import hashlib
    return hashlib.sha256(otp.encode()).hexdigest()

def send_otp_to_user(phone: str, otp: str):
    # Replace with real SMS provider in production
    print(f"[DEBUG SMS] OTP for {phone}: {otp}")


def is_valid_phone(phone: str) -> bool:
    # basic check: digits and length 10-15
    return bool(re.fullmatch(r"\d{10,15}", phone))




@router.get("/login-choice", response_class=HTMLResponse)
async def login_choice(request: Request):
    return templates.TemplateResponse("login_choice.html", {"request": request})


# ---------- Routes ----------
@router.get("/user/login", response_class=HTMLResponse)
async def user_login_page(request: Request):
    return templates.TemplateResponse("user_login.html", {"request": request})


@router.post("/user/send-otp")
async def send_otp(phone: str = Form(...)):
    if not is_valid_phone(phone):
        return JSONResponse({"error": "Invalid phone number"}, status_code=400)

    rate_key = f"otp_rate:{phone}"
    if r.exists(rate_key):
        return JSONResponse({"error": "OTP recently sent. Try again later."}, status_code=429)

    otp = str(random.randint(100000, 999999))
    r.setex(f"otp:{phone}", OTP_EXPIRY, hash_otp(otp))
    r.setex(rate_key, RATE_LIMIT_SECONDS, "1")
    send_otp_to_user(phone, otp)

    return JSONResponse({"message": "OTP sent successfully", "expires_in": OTP_EXPIRY})


@router.post("/user/verify-otp")
async def verify_otp(request: Request, phone: str = Form(...), otp: str = Form(...), db: Session = Depends(get_db)):
    otp_key = f"otp:{phone}"
    stored_hash = r.get(otp_key)
    if not stored_hash:
        return JSONResponse({"error": "OTP expired or not found"}, status_code=400)

    if hash_otp(otp) != stored_hash:
        return JSONResponse({"error": "Invalid OTP"}, status_code=401)

    # OTP is valid -> delete it
    r.delete(otp_key)

    # Create or fetch user
    user = db.query(User).filter(User.phone == phone).first()
    if not user:
        # create a minimal user record
        user = User(phone=phone)
        db.add(user)
        db.commit()
        db.refresh(user)

    # Create secure user session
    request.session.clear()  # clear any other session (admin)
    request.session["user_logged_in"] = True
    request.session["user_id"] = user.id
    request.session["user_phone"] = user.phone
    request.session["user_name"] = user.name or ""
    request.session["login_time"] = datetime.utcnow().isoformat()

    return RedirectResponse(url="/", status_code=303)


@router.get("/user/logout")
async def user_logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/", status_code=303)
