from pydantic import BaseModel, EmailStr, Field, validator
from typing import List, Optional
from enum import Enum

class Gender(str, Enum):
    male = "male"
    female = "female"
    other = "other"

class UserCreate(BaseModel):
    phone: str
    password: str
    email: Optional[EmailStr] = None
    name: Optional[str] = None

class UserOut(BaseModel):
    id: int
    phone: str
    email: Optional[EmailStr]
    name: Optional[str]

    class Config:
        orm_mode = True

class PassengerIn(BaseModel):
    name: str
    age: int
    gender: Gender
    seat_no: int
    contact: Optional[str]
    email: Optional[EmailStr]

    @validator('age')
    def age_positive(cls, v):
        if v <= 0:
            raise ValueError('age must be > 0')
        return v

class BookingIn(BaseModel):
    passengers: List[PassengerIn]
    free_cancellation: bool = False
    user_id: Optional[int] = None
