# app/routers/auth_router.py
from fastapi import APIRouter, Request, Form, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.db import SessionLocal
from app.models import User
import redis
import random
from datetime import datetime

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")

# Redis for OTP storage
r = redis.StrictRedis(host="localhost", port=6379, decode_responses=True)

ADMIN_USER = "admin"
ADMIN_PASS = "admin123"
DRIVER_USER = "driver"
DRIVER_PASS = "driver123"

# ---------- DB Dependency ----------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------- HOME ----------
# Removed - handled by main.py to serve index.html


# ---------- LOGIN PAGE ----------
@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})


# ---------- LOGIN HANDLER ----------
@router.post("/login")
async def login_handler(
    request: Request,
    username: str = Form(...),
    password: str = Form(""),
    db: Session = Depends(get_db),
):
    # 1) ADMIN LOGIN
    if username == ADMIN_USER and password == ADMIN_PASS:
        request.session.clear()
        request.session["is_authenticated"] = True
        request.session["is_admin"] = True
        request.session["admin_username"] = ADMIN_USER
        return RedirectResponse("/admin", status_code=303)

    # 2) DRIVER LOGIN
    if username == DRIVER_USER and password == DRIVER_PASS:
        request.session.clear()
        request.session["is_authenticated"] = True
        request.session["is_driver"] = True
        request.session["driver_username"] = DRIVER_USER
        return RedirectResponse("/driver", status_code=303)

    # 3) USER LOGIN (OTP flow)
    phone = username.strip()

    if not phone.isdigit() or len(phone) < 10:
        return templates.TemplateResponse(
            "login.html",
            {"request": request, "error": "Please enter a valid phone number"},
            status_code=400,
        )

    # Generate OTP
    otp = str(random.randint(100000, 999999))
    r.setex(f"otp:{phone}", 300, otp)  # 5 min
    print(f"[DEBUG OTP] Sending OTP to {phone}: {otp}")

    return templates.TemplateResponse(
        "verify_otp.html",
        {"request": request, "phone": phone},
    )


# ---------- VERIFY OTP ----------
@router.post("/verify-otp")
async def verify_otp(
    request: Request,
    phone: str = Form(...),
    otp: str = Form(...),
    db: Session = Depends(get_db),
):
    saved = r.get(f"otp:{phone}")
    if not saved or saved != otp:
        return templates.TemplateResponse(
            "verify_otp.html",
            {"request": request, "phone": phone, "error": "Invalid or expired OTP"},
            status_code=400,
        )

    # Consume OTP
    r.delete(f"otp:{phone}")

    # Fetch / create user
    user = db.query(User).filter(User.phone == phone).first()
    if not user:
        user = User(phone=phone)
        db.add(user)
        db.commit()
        db.refresh(user)

    # Create user session
    request.session.clear()
    request.session["is_authenticated"] = True
    request.session["is_admin"] = False
    request.session["is_driver"] = False
    request.session["user_logged_in"] = True
    request.session["user_id"] = user.id
    request.session["user_phone"] = user.phone
    request.session["user_name"] = user.name or ""
    request.session["login_time"] = datetime.utcnow().isoformat()

    return RedirectResponse("/user/profile", status_code=303)


# ---------- LOGOUT ----------
@router.get("/logout")
async def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/login", status_code=303)
