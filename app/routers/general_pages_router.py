# app/routers/general_pages_router.py
from fastapi import APIRouter, Request, Form, Depends, Query
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from datetime import datetime, date
from typing import Optional

from app.db import SessionLocal
from app.models import Booking, Passenger, User

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


# ---------- DB Dependency ----------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------- TRAIN TICKETS ----------
@router.get("/train-tickets", response_class=HTMLResponse)
async def train_tickets(request: Request):
    return templates.TemplateResponse("train_tickets.html", {"request": request})


# ---------- HOTELS ----------
@router.get("/hotels", response_class=HTMLResponse)
async def hotels(request: Request):
    return templates.TemplateResponse("hotels.html", {"request": request})


# ---------- CAB RENTAL ----------
@router.get("/cab-rental", response_class=HTMLResponse)
async def cab_rental(request: Request):
    return templates.TemplateResponse("cab_rental.html", {"request": request})


# ---------- PILGRIMAGE ----------
@router.get("/pilgrimage", response_class=HTMLResponse)
async def pilgrimage(request: Request):
    return templates.TemplateResponse("pilgrimage.html", {"request": request})


# ---------- OFFERS ----------
@router.get("/offers", response_class=HTMLResponse)
async def offers(request: Request):
    return templates.TemplateResponse("offers.html", {"request": request})


# ---------- HELP ----------
@router.get("/help", response_class=HTMLResponse)
async def help_page(request: Request):
    return templates.TemplateResponse("help.html", {"request": request})


# ---------- CUSTOMER SUPPORT ----------
@router.get("/customer-support", response_class=HTMLResponse)
async def customer_support(request: Request):
    return templates.TemplateResponse("customer_support.html", {"request": request})


# ---------- TRACK BOOKING ----------
@router.get("/track-booking", response_class=HTMLResponse)
async def track_booking_page(request: Request):
    return templates.TemplateResponse("track_booking.html", {"request": request})


@router.post("/track-booking", response_class=HTMLResponse)
async def track_booking_submit(
    request: Request,
    booking_ref: str = Form(...),
    phone: str = Form(...),
    db: Session = Depends(get_db),
):
    booking = db.query(Booking).filter(Booking.booking_ref == booking_ref).first()
    
    if not booking:
        return templates.TemplateResponse(
            "track_booking.html",
            {
                "request": request,
                "error": "Booking not found. Please check your booking reference number.",
            },
        )
    
    # Normalize phone number (remove spaces, dashes, etc.)
    phone_clean = phone.strip().replace(" ", "").replace("-", "").replace("+", "")
    
    # Verify phone number - check both user phone and passenger contact numbers
    phone_matches = False
    
    # Check user phone if booking has a user_id
    if booking.user_id:
        user = db.query(User).filter(User.id == booking.user_id).first()
        if user:
            user_phone_clean = user.phone.strip().replace(" ", "").replace("-", "").replace("+", "")
            if user_phone_clean == phone_clean:
                phone_matches = True
    
    # Also check passenger contact numbers
    passengers = db.query(Passenger).filter(Passenger.booking_id == booking.id).all()
    if not phone_matches:
        for passenger in passengers:
            if passenger.contact:
                passenger_phone_clean = passenger.contact.strip().replace(" ", "").replace("-", "").replace("+", "")
                if passenger_phone_clean == phone_clean:
                    phone_matches = True
                    break
    
    # If phone doesn't match, return error
    if not phone_matches:
        return templates.TemplateResponse(
            "track_booking.html",
            {
                "request": request,
                "error": "Phone number does not match. Please check your details.",
            },
        )
    
    return templates.TemplateResponse(
        "track_booking_result.html",
        {
            "request": request,
            "booking": booking,
            "passengers": passengers,
        },
    )


# ---------- CANCEL TICKET ----------
@router.get("/cancel-ticket", response_class=HTMLResponse)
async def cancel_ticket_page(request: Request):
    return templates.TemplateResponse("cancel_ticket.html", {"request": request})


@router.post("/cancel-ticket", response_class=HTMLResponse)
async def cancel_ticket_submit(
    request: Request,
    booking_ref: str = Form(...),
    phone: str = Form(...),
    db: Session = Depends(get_db),
):
    booking = db.query(Booking).filter(Booking.booking_ref == booking_ref).first()
    
    if not booking:
        return templates.TemplateResponse(
            "cancel_ticket.html",
            {
                "request": request,
                "error": "Booking not found. Please check your booking reference number.",
            },
        )
    
    # Normalize phone number (remove spaces, dashes, etc.)
    phone_clean = phone.strip().replace(" ", "").replace("-", "").replace("+", "")
    
    # Verify phone number - check both user phone and passenger contact numbers
    phone_matches = False
    
    # Check user phone if booking has a user_id
    if booking.user_id:
        user = db.query(User).filter(User.id == booking.user_id).first()
        if user:
            user_phone_clean = user.phone.strip().replace(" ", "").replace("-", "").replace("+", "")
            if user_phone_clean == phone_clean:
                phone_matches = True
    
    # Also check passenger contact numbers
    passengers = db.query(Passenger).filter(Passenger.booking_id == booking.id).all()
    if not phone_matches:
        for passenger in passengers:
            if passenger.contact:
                passenger_phone_clean = passenger.contact.strip().replace(" ", "").replace("-", "").replace("+", "")
                if passenger_phone_clean == phone_clean:
                    phone_matches = True
                    break
    
    # If phone doesn't match, return error
    if not phone_matches:
        return templates.TemplateResponse(
            "cancel_ticket.html",
            {
                "request": request,
                "error": "Phone number does not match. Please check your details.",
            },
        )
    
    # Check if already cancelled
    if booking.status == "Cancelled":
        return templates.TemplateResponse(
            "cancel_ticket.html",
            {
                "request": request,
                "error": "This booking has already been cancelled.",
            },
        )
    
    # Check if travel date has passed
    if booking.travel_date < date.today():
        return templates.TemplateResponse(
            "cancel_ticket.html",
            {
                "request": request,
                "error": "Cannot cancel past bookings.",
            },
        )
    
    # Cancel booking
    booking.status = "Cancelled"
    passengers = db.query(Passenger).filter(Passenger.booking_id == booking.id).all()
    for passenger in passengers:
        passenger.status = "Cancelled"
    
    db.commit()
    
    return templates.TemplateResponse(
        "cancel_ticket_success.html",
        {
            "request": request,
            "booking": booking,
            "refund_amount": booking.total_amount * 0.8 if booking.free_cancellation else booking.total_amount * 0.5,
        },
    )


# ---------- PRINT TICKET SEARCH PAGE ----------
@router.get("/print-ticket", response_class=HTMLResponse)
async def print_ticket_search_page(request: Request):
    return templates.TemplateResponse("print_ticket_search.html", {"request": request})


# ---------- BUS HIRE ----------
@router.get("/bus-hire", response_class=HTMLResponse)
async def bus_hire(request: Request):
    return templates.TemplateResponse("bus_hire.html", {"request": request})


# ---------- ABOUT US ----------
@router.get("/about-us", response_class=HTMLResponse)
async def about_us(request: Request):
    return templates.TemplateResponse("about_us.html", {"request": request})


# ---------- MY BOOKINGS ----------
@router.get("/my-bookings", response_class=HTMLResponse)
async def my_bookings(request: Request, db: Session = Depends(get_db)):
    if not request.session.get("user_logged_in"):
        return RedirectResponse(url="/login", status_code=303)
    
    user_id = request.session.get("user_id")
    bookings = db.query(Booking).filter(Booking.user_id == user_id).order_by(Booking.created_at.desc()).all()
    
    bookings_with_passengers = []
    for booking in bookings:
        passengers = db.query(Passenger).filter(Passenger.booking_id == booking.id).all()
        bookings_with_passengers.append({
            "booking": booking,
            "passengers": passengers,
        })
    
    return templates.TemplateResponse(
        "my_bookings.html",
        {
            "request": request,
            "bookings": bookings_with_passengers,
        },
    )


# ---------- WALLET ----------
@router.get("/wallet", response_class=HTMLResponse)
async def wallet(request: Request, db: Session = Depends(get_db)):
    if not request.session.get("user_logged_in"):
        return RedirectResponse(url="/login", status_code=303)
    
    user_id = request.session.get("user_id")
    user = db.query(User).filter(User.id == user_id).first()
    
    # Mock wallet balance (you can add wallet model later)
    wallet_balance = 0.0
    
    return templates.TemplateResponse(
        "wallet.html",
        {
            "request": request,
            "user": user,
            "wallet_balance": wallet_balance,
        },
    )

