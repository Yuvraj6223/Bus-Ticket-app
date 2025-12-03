from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    Float,
    Date,
    DateTime,
    ForeignKey,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db import Base


# ===========================
#        USER MODEL
# ===========================
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    phone = Column(String(15), unique=True, nullable=False)
    name = Column(String(100), nullable=True)
    email = Column(String(100), nullable=True)

    # Relationship → All bookings for this user
    bookings = relationship("Booking", back_populates="user")


# ===========================
#        BOOKING MODEL
# ===========================
class Booking(Base):
    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True, index=True)
    booking_ref = Column(String(20), unique=True, nullable=False)

    from_city = Column(String(50), nullable=False)
    to_city = Column(String(50), nullable=False)
    travel_date = Column(Date, nullable=False)

    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    status = Column(String(20), default="Confirmed")
    free_cancellation = Column(Boolean, default=False)
    total_amount = Column(Float)

    # NEW → Fix your admin dashboard crash
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    user = relationship("User", back_populates="bookings")
    passengers = relationship("Passenger", back_populates="booking")


# ===========================
#     PASSENGER MODEL
# ===========================
class Passenger(Base):
    __tablename__ = "passengers"

    id = Column(Integer, primary_key=True, index=True)
    booking_id = Column(Integer, ForeignKey("bookings.id"))
    name = Column(String(50))
    age = Column(Integer)
    gender = Column(String(10))
    seat_no = Column(Integer)
    contact = Column(String(15))
    email = Column(String(100))
    fare = Column(Float)
    status = Column(String(20))

    booking = relationship("Booking", back_populates="passengers")


# ===========================
#        SEAT MODEL
# ===========================
class Seat(Base):
    __tablename__ = "seats"

    id = Column(Integer, primary_key=True, index=True)
    seat_no = Column(Integer, unique=True)
    price = Column(Float)
    gender_restriction = Column(String(10), nullable=True)

    is_booked = Column(Boolean, default=False)
    booking_id = Column(Integer, ForeignKey("bookings.id"), nullable=True)


# ===========================
#        BUS MODEL
# ===========================
class Bus(Base):
    __tablename__ = "buses"

    id = Column(Integer, primary_key=True, index=True)
    bus_number = Column(String(50), unique=True, nullable=False)

    route_from = Column(String(100), nullable=False)
    route_to = Column(String(100), nullable=False)
    operator = Column(String(100), nullable=False)
    fare = Column(Float, nullable=False)

    # optional later: relationship("Booking") if one bus has multiple trips
