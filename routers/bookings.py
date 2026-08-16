from fastapi import status, HTTPException, Depends, APIRouter
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import get_db
from models import Service, Staff, Availability, Booking, BookingStatus

from datetime import timedelta

from schemas import (
BookingCreate,
BookingRead,
)

router = APIRouter(
    prefix="/bookings",
    tags=["bookings"],
)

@router.post("",
          response_model=BookingRead,
          status_code=status.HTTP_201_CREATED,)
def create_booking(booking: BookingCreate,
                   database: Session = Depends(get_db),):
    staff = database.get(Staff, booking.staff_id)

    if staff is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Staff not found",
        )
    service = database.get(Service, booking.service_id)

    if service is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service not found",
        )
    ends_at = booking.starts_at + timedelta(
        minutes=service.duration_minutes
    )

    availability_statement = select(Availability).where(
        Availability.staff_id == booking.staff_id,
        Availability.starts_at <= booking.starts_at,
        Availability.ends_at >= ends_at,
    )

    matching_availability = database.scalar(
        availability_statement
    )

    if matching_availability is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Booking is outside the staff member's availability",
        )

    overlap_statement = select(Booking).where(
        Booking.staff_id == booking.staff_id,
        Booking.status == BookingStatus.CONFIRMED,
        Booking.starts_at < ends_at,
        Booking.ends_at > booking.starts_at,
    )

    overlapping_booking = database.scalar(overlap_statement)

    if overlapping_booking is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Staff member is already booked during this time",
        )

    database_booking = Booking(
        customer_name = booking.customer_name,
        customer_email = booking.customer_email,
        staff_id = booking.staff_id,
        service_id = booking.service_id,
        starts_at = booking.starts_at,
        ends_at = ends_at,
        status = BookingStatus.CONFIRMED,
    )

    database.add(database_booking)
    database.commit()
    database.refresh(database_booking)

    return database_booking


@router.get("", response_model=list[BookingRead],)
def list_bookings(
        database: Session = Depends(get_db)
):
    statement = select(Booking)
    return database.scalars(statement).all()

@router.get("/{booking_id}", response_model=BookingRead,)
def get_booking(
        booking_id: int,
        database: Session = Depends(get_db),
):
    booking = database.get(Booking, booking_id)

    if booking is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booking not found",
        )

    return booking

@router.post("/{booking_id}/cancel", response_model=BookingRead,)
def cancel_booking(
        booking_id: int,
        database: Session = Depends(get_db),
):
    booking = database.get(Booking, booking_id)

    if booking is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booking not found",
        )

    if booking.status == BookingStatus.CANCELLED:
        return booking

    if booking.status != BookingStatus.CONFIRMED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only confirmed bookings can be canceled",
        )

    booking.status = BookingStatus.CANCELLED

    database.commit()
    database.refresh(booking)

    return booking