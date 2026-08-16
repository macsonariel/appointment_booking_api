from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database import get_db
from models import Service
from schemas import ServiceCreate, ServiceRead

router = APIRouter(
    prefix="/services",
    tags=["services"],
)

@router.post("",
          response_model=ServiceRead,
          status_code=status.HTTP_201_CREATED)
def create_service(
        service: ServiceCreate,
        database: Session = Depends(get_db)):

    database_service = Service(
        name=service.name,
        duration_minutes=service.duration_minutes,
    )
    database.add(database_service)

    try:
        database.commit()
    except IntegrityError:
        database.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A service with that name already exists."
        )

    database.refresh(database_service)
    return database_service

@router.get("", response_model=list[ServiceRead])
def list_services(
        database: Session = Depends(get_db),):
    statement = select(Service)
    return database.scalars(statement).all()

@router.get("/{service_id}", response_model=ServiceRead)
def get_service(
        service_id: int,
        database: Session = Depends(get_db),):

    service = database.get(Service, service_id)

    if service is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service not found"
        )
    return service