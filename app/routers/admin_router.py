from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.db import SessionLocal
from app import models

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


# ---------- Database Dependency ----------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------- Admin Dashboard ----------
@router.get("/admin", response_class=HTMLResponse)
def admin_dashboard(request: Request, db: Session = Depends(get_db)):
    # ✅ Authentication check
    if not request.session.get("admin_logged_in"):
        return RedirectResponse(url="/admin/login", status_code=303)
    # Summary stats
    total_bookings = db.query(models.Booking).count()
    active_bookings = db.query(models.Booking).filter(models.Booking.status == "Confirmed").count()
    cancelled_bookings = db.query(models.Booking).filter(models.Booking.status == "Cancelled").count()
    total_revenue = db.query(models.Booking).with_entities(models.Booking.total_amount).all()
    total_revenue = sum([b.total_amount or 0 for b in total_revenue])

    # Recent bookings
    recent_bookings = (
        db.query(models.Booking)
        .order_by(models.Booking.created_at.desc())
        .limit(50)
        .all()
    )

    # Enrich with passenger counts
    enriched_bookings = []
    for b in recent_bookings:
        passenger_count = (
            db.query(models.Passenger).filter(models.Passenger.booking_id == b.id).count()
        )
        enriched_bookings.append({
            "ref": b.booking_ref,
            "from_city": b.from_city,
            "to_city": b.to_city,
            "travel_date": b.travel_date.strftime("%Y-%m-%d") if b.travel_date else "",
            "status": b.status,
            "created_at": b.created_at.strftime("%Y-%m-%d %H:%M:%S") if b.created_at else "",
            "free_cancellation": b.free_cancellation,
            "passenger_count": passenger_count,
            "total_amount": b.total_amount,
        })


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
# ---------- Admin Login ----------
@router.get("/admin/login", response_class=HTMLResponse)
def admin_login_page(request: Request):
    return templates.TemplateResponse("admin_login.html", {"request": request})


@router.post("/admin/login")
def admin_login(request: Request, username: str = Form(...), password: str = Form(...)):
    # ✅ Static credentials (you can later fetch from DB if you want)
    if username == "admin" and password == "admin123":
        request.session["admin_logged_in"] = True
        return RedirectResponse(url="/admin", status_code=303)
    return templates.TemplateResponse(
        "admin_login.html",
        {"request": request, "error": "Invalid credentials!"},
        status_code=401,
    )


# ---------- Admin Logout ----------
@router.get("/admin/logout")
def admin_logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/admin/login", status_code=303)