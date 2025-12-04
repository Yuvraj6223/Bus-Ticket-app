# app/routers/driver_router.py
from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.db import SessionLocal
from app.models import Booking, Passenger, User
from datetime import datetime

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


# ---------- DB Dependency ----------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------- Helper ----------
def driver_only(request: Request) -> bool:
    return bool(request.session.get("is_authenticated") and request.session.get("is_driver"))


# ---------- DRIVER DASHBOARD ----------
@router.get("/driver", response_class=HTMLResponse)
def driver_dashboard(request: Request, db: Session = Depends(get_db)):
    if not driver_only(request):
        return RedirectResponse("/login", status_code=303)

    # Get all bookings with passenger details
    bookings = (
        db.query(Booking)
        .filter(Booking.status == "Confirmed")
        .order_by(Booking.travel_date.asc(), Booking.created_at.desc())
        .all()
    )

    enriched_bookings = []
    for booking in bookings:
        passengers = (
            db.query(Passenger)
            .filter(Passenger.booking_id == booking.id)
            .order_by(Passenger.seat_no.asc())
            .all()
        )

        user = None
        if booking.user_id:
            user = db.query(User).filter(User.id == booking.user_id).first()

        enriched_bookings.append({
            "booking": booking,
            "passengers": passengers,
            "user": user,
            "passenger_count": len(passengers),
        })

    # Summary statistics
    total_passengers = sum([len(b["passengers"]) for b in enriched_bookings])
    total_bookings = len(enriched_bookings)
    
    # Group by travel date
    bookings_by_date = {}
    for item in enriched_bookings:
        date_str = item["booking"].travel_date.strftime("%Y-%m-%d") if item["booking"].travel_date else "Unknown"
        if date_str not in bookings_by_date:
            bookings_by_date[date_str] = []
        bookings_by_date[date_str].append(item)

    return templates.TemplateResponse(
        "driver_dashboard.html",
        {
            "request": request,
            "bookings": enriched_bookings,
            "bookings_by_date": bookings_by_date,
            "summary": {
                "total_bookings": total_bookings,
                "total_passengers": total_passengers,
            },
        },
    )


