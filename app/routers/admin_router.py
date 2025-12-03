# app/routers/admin_router.py
from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.db import SessionLocal
from app import models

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
def admin_only(request: Request) -> bool:
    return bool(request.session.get("is_authenticated") and request.session.get("is_admin"))


# ---------- ADMIN DASHBOARD ----------
@router.get("/admin", response_class=HTMLResponse)
def dashboard(request: Request, db: Session = Depends(get_db)):
    if not admin_only(request):
        return RedirectResponse("/login", status_code=303)

    # Summary metrics
    total_bookings = db.query(models.Booking).count()
    active_bookings = db.query(models.Booking).filter(models.Booking.status == "Confirmed").count()
    cancelled_bookings = db.query(models.Booking).filter(models.Booking.status == "Cancelled").count()

    revenue_rows = db.query(models.Booking.total_amount).all()
    total_revenue = sum([row.total_amount or 0 for row in revenue_rows])

    # All bookings (admin can see everything)
    recent = (
        db.query(models.Booking)
        .order_by(models.Booking.created_at.desc())
        .all()
    )

    enriched_bookings = []
    for b in recent:
        passenger_count = (
            db.query(models.Passenger)
            .filter(models.Passenger.booking_id == b.id)
            .count()
        )

        enriched_bookings.append(
            {
                "ref": b.booking_ref,
                "from_city": b.from_city,
                "to_city": b.to_city,
                "travel_date": b.travel_date.strftime("%Y-%m-%d") if b.travel_date else "",
                "status": b.status,
                "created_at": b.created_at.strftime("%Y-%m-%d %H:%M:%S") if b.created_at else "",
                "free_cancellation": b.free_cancellation,
                "passenger_count": passenger_count,
                "total_amount": float(b.total_amount or 0),
            }
        )

    return templates.TemplateResponse(
        "admin_dashboard.html",
        {
            "request": request,
            "summary": {
                "total_bookings": total_bookings,
                "active_bookings": active_bookings,
                "cancelled_bookings": cancelled_bookings,
                "total_revenue": total_revenue,
            },
            "bookings": enriched_bookings,
        },
    )
