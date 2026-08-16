from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import get_db
from models import Availability, Staff
from schemas import StaffRead, StaffCreate, AvailabilityRead, AvailabilityCreate

router = APIRouter(
    prefix="/staff",
    tags=["staff"],
)

@router.post("", response_model=StaffRead, status_code=status.HTTP_201_CREATED,)
def create_staff(
        staff: StaffCreate,
        database: Session = Depends(get_db),
):
    database_staff = Staff(name=staff.name)

    database.add(database_staff)
    database.commit()
    database.refresh(database_staff)

    return database_staff

@router.get("", response_model=list[StaffRead])
def list_staff(database: Session = Depends(get_db),):
    statement = select(Staff)
    return database.scalars(statement).all()

@router.get("/{staff_id}", response_model=StaffRead)
def get_staff(
        staff_id: int,
        database: Session = Depends(get_db),
):
    staff = database.get(Staff, staff_id)

    if staff is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Staff not found"
        )
    return staff

@router.post("/{staff_id}/availability",
          response_model=AvailabilityRead,
          status_code=status.HTTP_201_CREATED)
def create_availability(
        staff_id: int,
        availability: AvailabilityCreate,
        database: Session = Depends(get_db),
):
    staff = database.get(Staff, staff_id)

    if staff is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Staff not found",
        )
    database_availability = Availability(
        staff_id=staff_id,
        starts_at=availability.starts_at,
        ends_at=availability.ends_at,
    )

    database.add(database_availability)
    database.commit()
    database.refresh(database_availability)

    return database_availability

@router.get("/{staff_id}/availability",
         response_model=list[AvailabilityRead],)
def list_availability(
        staff_id: int,
        database: Session = Depends(get_db),
):
    staff = database.get(Staff, staff_id)

    if staff is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Staff not found",
        )

    statement = select(Availability).where(
        Availability.staff_id == staff_id
    )

    return database.scalars(statement).all()
