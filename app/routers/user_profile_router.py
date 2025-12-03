# app/routers/user_profile_router.py
from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.db import SessionLocal
from app.models import User, Booking, Passenger

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def user_only(request: Request) -> bool:
    return bool(request.session.get("user_logged_in") and not request.session.get("is_admin", False))


@router.get("/user/profile", response_class=HTMLResponse)
async def profile(request: Request, db: Session = Depends(get_db)):
    if not user_only(request):
        return RedirectResponse("/login", status_code=303)

    user_id = request.session.get("user_id")
    user = db.query(User).filter(User.id == user_id).first()

    bookings = (
        db.query(Booking)
        .filter(Booking.user_id == user_id)
        .order_by(Booking.travel_date.desc())
        .all()
    )

    return templates.TemplateResponse(
        "user_profile.html",
        {
            "request": request,
            "user": user,
            "bookings": bookings,
        },
    )


@router.post("/user/profile/update")
async def update_profile(
    request: Request,
    name: str = Form(...),
    email: str = Form(...),
    db: Session = Depends(get_db),
):
    if not user_only(request):
        return RedirectResponse("/login", status_code=303)

    user_id = request.session.get("user_id")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return RedirectResponse("/login", status_code=303)

    user.name = name.strip()
    user.email = email.strip()
    db.commit()

    # keep header updated
    request.session["user_name"] = user.name

    return RedirectResponse("/user/profile", status_code=303)
