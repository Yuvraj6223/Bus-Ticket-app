from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import RedirectResponse, HTMLResponse
from sqlalchemy.orm import Session
from app.db import SessionLocal
from app import models, auth
from starlette.templating import Jinja2Templates
from app.schemas import UserCreate
import asyncio

templates = Jinja2Templates(directory="app/templates")
router = APIRouter()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@router.post("/send-otp")
async def send_otp_endpoint(phone_or_email: str = Form(...)):
    # send OTP and return simple success message
    await auth.send_otp(phone_or_email)
    return {"status": "otp_sent"}

@router.post("/verify-otp")
async def verify_otp_endpoint(phone_or_email: str = Form(...), otp: str = Form(...)):
    ok = await auth.verify_otp(phone_or_email, otp)
    if ok:
        token = auth.create_access_token({"sub": phone_or_email})
        return {"access_token": token}
    return {"error": "invalid_otp"}
