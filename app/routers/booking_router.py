from fastapi import APIRouter, Request, Form, Depends, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.db import SessionLocal
from app.models import Booking, Passenger, Seat, User
import redis, json, uuid
from datetime import datetime

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


# ---------- Database Dependency ----------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------- Redis Connection ----------
r = redis.StrictRedis(host="localhost", port=6379, decode_responses=True)


# ---------- Seat Lock / Unlock ----------
def lock_seat(travel_date, seat_no, token):
    key = f"locks:{travel_date}"
    if r.hexists(key, seat_no):
        return False
    r.hset(key, seat_no, token)
    return True


def unlock_seat(travel_date, seat_no, token):
    key = f"locks:{travel_date}"
    if r.hget(key, seat_no) == token:
        r.hdel(key, seat_no)
        return True
    return False


# ---------- SEAT MAP ----------
@router.api_route("/seatmap", methods=["GET", "POST"], response_class=HTMLResponse)
async def seatmap(
    request: Request,
    from_city: str = Form(None),
    to_city: str = Form(None),
    travel_date: str = Form(None),
    women_only: str = Form(None),
    db: Session = Depends(get_db),
):
    """
    Renders seat map for given route/date.
    Prevents admin from accessing the booking interface.
    """
    # ❌ Prevent Admin from booking
    if request.session.get("admin_logged_in"):
        return HTMLResponse("<h3>Admins are not allowed to book tickets.</h3>", status_code=403)

    # Handle both POST form data and GET query params
    from_city = from_city or request.query_params.get("from_city")
    to_city = to_city or request.query_params.get("to_city")
    travel_date = travel_date or request.query_params.get("travel_date")

    if not from_city or not to_city or not travel_date:
        return HTMLResponse("<h3>Missing travel details. Please go back and enter route info.</h3>", status_code=400)

    seats = db.query(Seat).order_by(Seat.seat_no).all()

    # Optional women-only seat restriction
    if women_only:
        for seat in seats:
            if seat.gender_restriction != "female":
                seat.gender_restriction = "female"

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


# ---------- LOCK SEAT ----------
@router.post("/lock-seat")
async def lock_seat_api(
    travel_date: str = Form(...), seat_no: str = Form(...), token: str = Form(...)
):
    if lock_seat(travel_date, seat_no, token):
        return {"message": "Seat locked"}
    return JSONResponse({"message": "Seat already locked"}, status_code=400)


# ---------- UNLOCK SEAT ----------
@router.post("/unlock-seat")
async def unlock_seat_api(
    travel_date: str = Form(...), seat_no: str = Form(...), token: str = Form(...)
):
    unlock_seat(travel_date, seat_no, token)
    return {"message": "Seat unlocked"}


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
    """
    Handles booking confirmation.
    Only logged-in users can book. Admins are restricted.
    """

    # ❌ Prevent Admin from booking
    if request.session.get("admin_logged_in"):
        return HTMLResponse("<h3>Admins cannot make bookings.</h3>", status_code=403)

    # ✅ Ensure only logged-in user can book
    user_id = request.session.get("user_id")
    if not user_id:
        return HTMLResponse("<h3>Please login as a user to book tickets.</h3>", status_code=401)

    try:
        data = json.loads(passengers_json)
        passengers = data.get("passengers", [])

        if not passengers:
            return HTMLResponse("<h3>No passengers provided</h3>", status_code=400)

        # Convert travel date
        travel_date = datetime.strptime(travel_date, "%Y-%m-%d").date()

        # Generate booking reference
        booking_ref = str(uuid.uuid4())[:8]
        total_amount = len(passengers) * 1300.0

        # ✅ Fetch user from DB
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return HTMLResponse("<h3>User not found. Please login again.</h3>", status_code=401)

        # ✅ Create booking record with user_id
        booking = Booking(
            booking_ref=booking_ref,
            from_city=from_city,
            to_city=to_city,
            travel_date=travel_date,
            user_id=user.id,
            status="Confirmed",
            free_cancellation=(free_cancellation.lower() == "true"),
            total_amount=total_amount,
        )

        db.add(booking)
        db.flush()  # Get booking.id

        # ✅ Add passenger records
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

        db.commit()

        return RedirectResponse(
            url=f"/booking-confirm?booking_ref={booking_ref}", status_code=303
        )

    except Exception as e:
        print("Booking error:", e)
        db.rollback()
        return HTMLResponse(f"<h3>Booking failed: {e}</h3>", status_code=500)


# ---------- CONFIRMATION PAGE ----------
@router.get("/booking-confirm", response_class=HTMLResponse)
async def booking_confirm(request: Request, booking_ref: str, db: Session = Depends(get_db)):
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


# ---------- CANCEL BOOKING ----------
@router.post("/cancel-booking")
async def cancel_booking(
    request: Request,
    booking_ref: str = Form(...),
    seat_no: str = Form(None),
    db: Session = Depends(get_db),
):
    booking = db.query(Booking).filter(Booking.booking_ref == booking_ref).first()
    if not booking:
        return JSONResponse({"error": "Booking not found"}, status_code=404)

    if booking.status != "Confirmed":
        return JSONResponse({"error": "Booking not active"}, status_code=400)

    # Cancel specific seat
    if seat_no:
        passenger = (
            db.query(Passenger)
            .filter(Passenger.booking_id == booking.id, Passenger.seat_no == seat_no)
            .first()
        )

        if not passenger:
            return JSONResponse({"error": "Seat not found"}, status_code=404)

        passenger.status = "Cancelled"

        deduction = 0 if booking.free_cancellation else passenger.fare * 0.10
        booking.total_amount -= (passenger.fare - deduction)

        db.commit()

        unlock_seat(str(booking.travel_date), seat_no, "any")

        # Update booking if all seats cancelled
        active = (
            db.query(Passenger)
            .filter(Passenger.booking_id == booking.id, Passenger.status == "Confirmed")
            .count()
        )
        if active == 0:
            booking.status = "Cancelled"
            db.commit()

        return JSONResponse(
            {
                "message": f"Seat {seat_no} cancelled",
                "new_amount": booking.total_amount,
                "booking_status": booking.status,
            }
        )

    # Cancel entire booking
    booking.status = "Cancelled"
    for p in booking.passengers:
        p.status = "Cancelled"
        unlock_seat(str(booking.travel_date), p.seat_no, "any")

    db.commit()

    return RedirectResponse(
        url=f"/booking-confirm?booking_ref={booking_ref}", status_code=303
    )


# ---------- PRINT TICKET ----------
@router.get("/print/{booking_ref}", response_class=HTMLResponse)
async def print_ticket(request: Request, booking_ref: str, db: Session = Depends(get_db)):
    """
    Print-friendly booking receipt page.
    """
    booking = db.query(Booking).filter(Booking.booking_ref == booking_ref).first()
    if not booking:
        return HTMLResponse("<h3>Booking not found</h3>", status_code=404)

    passengers = db.query(Passenger).filter(Passenger.booking_id == booking.id).all()

    return templates.TemplateResponse(
        "print_ticket.html",
        {
            "request": request,
            "booking": booking,
            "passengers": passengers,
        },
    )
