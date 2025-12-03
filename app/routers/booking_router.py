# app/routers/booking_router.py
from fastapi import APIRouter, Request, Form, Depends
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from datetime import datetime
import json
import uuid

from app.db import SessionLocal
from app.models import Booking, Passenger, Seat, User

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


# ---------- DB Dependency ----------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------- SEAT MAP ----------
@router.get("/seatmap", response_class=HTMLResponse)
async def seatmap(
    request: Request,
    from_city: str,
    to_city: str,
    travel_date: str,
    db: Session = Depends(get_db),
):
    # Block admin from booking flow
    if request.session.get("is_admin"):
        return HTMLResponse("<h3>Admins are not allowed to book tickets.</h3>", status_code=403)

    seats = db.query(Seat).order_by(Seat.seat_no).all()

    return templates.TemplateResponse(
        "seat_map.html",
        {
            "request": request,
            "from_city": from_city,
            "to_city": to_city,
            "travel_date": travel_date,
            "seats": seats,
        },
    )


# ---------- PASSENGER DETAILS PAGE ----------
@router.post("/passenger-details", response_class=HTMLResponse)
async def passenger_details(
    request: Request,
    from_city: str = Form(...),
    to_city: str = Form(...),
    travel_date: str = Form(...),
    selected_seats: str = Form(...),
):
    if request.session.get("is_admin"):
        return HTMLResponse("<h3>Admins cannot make bookings.</h3>", status_code=403)

    seats = [s.strip() for s in selected_seats.split(",") if s.strip()]
    if not seats:
        return HTMLResponse("<h3>No seats selected.</h3>", status_code=400)

    return templates.TemplateResponse(
        "passenger_details.html",
        {
            "request": request,
            "from_city": from_city,
            "to_city": to_city,
            "travel_date": travel_date,
            "seat_numbers": seats,
        },
    )


# ---------- BOOK SEATS ----------
@router.post("/book", response_class=HTMLResponse)
async def book(
    request: Request,
    from_city: str = Form(...),
    to_city: str = Form(...),
    travel_date: str = Form(...),
    passengers_json: str = Form(...),
    free_cancellation: str = Form(...),
    db: Session = Depends(get_db),
):
    if request.session.get("is_admin"):
        return HTMLResponse("<h3>Admins cannot make bookings.</h3>", status_code=403)

    try:
        data = json.loads(passengers_json)
        passengers = data.get("passengers", [])
    except Exception:
        return HTMLResponse("<h3>Invalid passenger data</h3>", status_code=400)

    if not passengers:
        return HTMLResponse("<h3>No passengers provided</h3>", status_code=400)

    travel_date_obj = datetime.strptime(travel_date, "%Y-%m-%d").date()
    booking_ref = str(uuid.uuid4())[:8]
    total_amount = len(passengers) * 1300.0

    user_id = None
    if request.session.get("user_logged_in"):
        user_id = request.session.get("user_id")

    booking = Booking(
        booking_ref=booking_ref,
        from_city=from_city,
        to_city=to_city,
        travel_date=travel_date_obj,
        user_id=user_id,
        status="Confirmed",
        free_cancellation=(free_cancellation.lower() == "true"),
        total_amount=total_amount,
    )
    db.add(booking)
    db.flush()

    for p in passengers:
        passenger = Passenger(
            booking_id=booking.id,
            name=p["name"],
            age=p["age"],
            gender=p["gender"].lower(),
            seat_no=p["seat_no"],
            contact=p["contact"],
            email=p["email"],
            fare=1300.0,
            status="Confirmed",
        )
        db.add(passenger)

        # Mark seat as booked (optional)
        seat = db.query(Seat).filter(Seat.seat_no == p["seat_no"]).first()
        if seat:
            seat.is_booked = True
            seat.booking_id = booking.id

    db.commit()

    return RedirectResponse(
        url=f"/booking-confirm?booking_ref={booking_ref}", status_code=303
    )


# ---------- BOOKING CONFIRM ----------
@router.get("/booking-confirm", response_class=HTMLResponse)
async def booking_confirm(
    request: Request, booking_ref: str, db: Session = Depends(get_db)
):
    booking = db.query(Booking).filter(Booking.booking_ref == booking_ref).first()
    if not booking:
        return HTMLResponse("<h3>Booking not found</h3>", status_code=404)

    passengers = db.query(Passenger).filter(Passenger.booking_id == booking.id).all()

    return templates.TemplateResponse(
        "booking_confirm.html",
        {
            "request": request,
            "booking": booking,
            "passengers": passengers,
        },
    )


from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
from app.db import SessionLocal
from app.models import Booking

router = APIRouter()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.get("/print/{booking_ref}", response_class=HTMLResponse)
def print_ticket(request: Request, booking_ref: str, db: Session = Depends(get_db)):
    booking = db.query(Booking).filter(Booking.booking_ref == booking_ref).first()

    if not booking:
        return HTMLResponse("<h1>Booking not found</h1>", status_code=404)

    return templates.TemplateResponse(
        "print_ticket.html",
        {"request": request, "booking": booking}
    )
