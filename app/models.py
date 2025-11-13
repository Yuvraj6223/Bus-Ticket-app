from sqlalchemy import Column, Integer, String, Boolean, Float, Date, ForeignKey, DateTime, func
from sqlalchemy.orm import relationship
from app.db import Base

# ------------------ User Table ------------------
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    phone = Column(String(20), unique=True, nullable=False, index=True)
    name = Column(String(100), nullable=True)
    email = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=False), server_default=func.now())

    # Relationship to bookings
    bookings = relationship("Booking", back_populates="user")


# ------------------ Booking Table ------------------
class Booking(Base):
    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True, index=True)
    booking_ref = Column(String(20), unique=True)
    from_city = Column(String(50), nullable=False)
    to_city = Column(String(50), nullable=False)
    travel_date = Column(Date, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # ✅ FIXED ForeignKey
    status = Column(String(20), default="confirmed")
    free_cancellation = Column(Boolean, default=False)
    total_amount = Column(Float)
    created_at = Column(DateTime(timezone=False), server_default=func.now())

    passengers = relationship("Passenger", back_populates="booking")
    user = relationship("User", back_populates="bookings")  # ✅ Added back_populates


# ------------------ Passenger Table ------------------
class Passenger(Base):
    __tablename__ = "passengers"

    id = Column(Integer, primary_key=True, index=True)
    booking_id = Column(Integer, ForeignKey("bookings.id"))  # ✅ INTEGER FOREIGN KEY
    name = Column(String(50))
    age = Column(Integer)
    gender = Column(String(10))
    seat_no = Column(Integer)
    contact = Column(String(15))
    email = Column(String(100))
    fare = Column(Float)
    status = Column(String(20))

    booking = relationship("Booking", back_populates="passengers")


# ------------------ Seat Table ------------------
class Seat(Base):
    __tablename__ = "seats"

    id = Column(Integer, primary_key=True, index=True)
    seat_no = Column(Integer, unique=True)
    price = Column(Float)
    gender_restriction = Column(String(10), nullable=True)
    is_booked = Column(Boolean, default=False)
    booking_id = Column(Integer, ForeignKey("bookings.id"), nullable=True)
