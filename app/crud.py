from sqlalchemy.orm import Session
from app import models, schemas
from app.utils import gen_booking_ref, adjacent_seats
from app.db import get_redis
import asyncio
import datetime

# create seats if not exist: seat 1..40 with base price pattern
def init_seats(db: Session):
    existing = db.query(models.Seat).count()
    if existing >= 40:
        return
    prices = [1300]*40
    # example: make some seats slightly more expensive near front/back
    for i in range(40):
        if i==0 or i==39:
            prices[i] = 1800 if i==0 else 1700
    for i in range(40):
        s = models.Seat(seat_no=i+1, price=prices[i], gender_restriction=None, is_booked=False)
        db.merge(s)
    db.commit()

async def lock_seat(date_str: str, seat_no: int, user_token: str):
    r = await get_redis()
    key = f"seat_lock:{date_str}:{seat_no}"
    # NX and set expiry 300
    res = await r.set(key, user_token, ex=300, nx=True)
    return res  # True if locked

async def unlock_seat(date_str: str, seat_no: int, user_token: str):
    r = await get_redis()
    key = f"seat_lock:{date_str}:{seat_no}"
    val = await r.get(key)
    if val == user_token:
        await r.delete(key)
        return True
    return False

async def is_locked(date_str: str, seat_no: int):
    r = await get_redis()
    key = f"seat_lock:{date_str}:{seat_no}"
    val = await r.get(key)
    return val is not None

# check adjacency rule for single woman
def check_single_woman_rule(db: Session, passenger):
    # if passenger is female and alone in booking, ensure adjacent seat occupied by female
    if passenger.gender != "female":
        return True, None
    row_adjs = adjacent_seats(passenger.seat_no)
    # check seat records - if any adj seat is booked by female
    for s in row_adjs:
        seat = db.query(models.Seat).filter(models.Seat.seat_no == s).first()
        if seat and seat.is_booked:
            # find passenger record
            p = db.query(models.Passenger).filter(models.Passenger.seat_no == s).first()
            if p and p.gender.value == 'female':
                return True, None
    # no adjacent female
    # return warning allowed True but message
    return True, "No adjacent female seat found. You may proceed but consider choosing adjacent female seat."

# actually book: mark seats, create booking and passengers
def create_booking(db: Session, booking_in: schemas.BookingIn, user_id=None):
    if len(booking_in.passengers) > 5:
        raise Exception("Cannot book more than 5 seats in single booking")
    # verify seats are available
    seat_nos = [p.seat_no for p in booking_in.passengers]
    seat_objs = db.query(models.Seat).filter(models.Seat.seat_no.in_(seat_nos)).with_for_update().all()
    if len(seat_objs) != len(seat_nos):
        raise Exception("Invalid seat number(s)")
    for s in seat_objs:
        if s.is_booked:
            raise Exception(f"Seat {s.seat_no} already booked")
        # gender restriction
        p = next(filter(lambda x: x.seat_no == s.seat_no, booking_in.passengers))
        if s.gender_restriction and s.gender_restriction != p.gender.value:
            raise Exception(f"Seat {s.seat_no} restricted to {s.gender_restriction}")

    # create booking
    booking_ref = gen_booking_ref()
    booking = models.Booking(
        booking_ref=booking_ref,
        user_id=user_id,
        status="confirmed",
        free_cancellation=booking_in.free_cancellation,
        total_amount=sum([db.query(models.Seat).filter(models.Seat.seat_no==p.seat_no).first().price for p in booking_in.passengers])
    )
    db.add(booking)
    db.flush()  # get id

    for p_in in booking_in.passengers:
        passenger = models.Passenger(
            booking_id=booking.id,
            name=p_in.name,
            age=p_in.age,
            gender=p_in.gender,
            seat_no=p_in.seat_no,
            contact=p_in.contact,
            email=p_in.email
        )
        db.add(passenger)
        # mark seat
        seat = db.query(models.Seat).filter(models.Seat.seat_no==p_in.seat_no).first()
        seat.is_booked = True
        seat.booking_id = booking.id

    db.commit()
    db.refresh(booking)
    return booking
