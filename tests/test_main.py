import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import Base, get_db
from main import app

test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(
    bind=test_engine,
    autoflush=False,
    expire_on_commit=False,
)

def override_get_db():
    database = TestingSessionLocal()

    try:
        yield database
    finally:
        database.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

@pytest.fixture(autouse=True)
def reset_test_database():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    yield

def test_read_root():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "message": "Appointment Booking API is running"
    }

def test_create_service():
    response = client.post(
        "/services",
        json={
            "name": "Haircut",
            "duration_minutes": 30,
        },
    )

    assert response.status_code == 201
    assert response.json() == {
        "id": 1,
        "name": "Haircut",
        "duration_minutes": 30,
    }

def create_booking_requirements():
    staff_response = client.post(
        "/staff",
        json={
            "name": "Sam",
        },
    )

    service_response = client.post(
        "/services",
        json={
            "name": "Haircut",
            "duration_minutes": 30,
        },
    )

    staff = staff_response.json()
    service = service_response.json()

    availability_response = client.post(
        f"/staff/{staff['id']}/availability",
        json={
            "starts_at": "2030-01-10T09:00:00",
            "ends_at": "2030-01-10T17:00:00",
        },
    )

    assert staff_response.status_code == 201
    assert service_response.status_code == 201
    assert availability_response.status_code == 201

    return staff, service


def make_booking_payload(
    staff_id: int,
    service_id: int,
    starts_at: str = "2030-01-10T10:00:00",
):
    return {
        "customer_name": "Lerato",
        "customer_email": "lerato@example.com",
        "staff_id": staff_id,
        "service_id": service_id,
        "starts_at": starts_at,
    }

def test_create_booking():
    staff, service = create_booking_requirements()

    payload = make_booking_payload(
        staff_id=staff["id"],
        service_id=service["id"],
    )

    response = client.post(
        "/bookings",
        json=payload,
    )

    assert response.status_code == 201
    assert response.json()["status"] == "confirmed"
    assert response.json()["starts_at"] == "2030-01-10T10:00:00"
    assert response.json()["ends_at"] == "2030-01-10T10:30:00"

def test_reject_overlapping_booking():
    staff, service = create_booking_requirements()

    first_payload = make_booking_payload(
        staff_id=staff["id"],
        service_id=service["id"],
        starts_at="2030-01-10T10:00:00",
    )

    first_response = client.post(
        "/bookings",
        json=first_payload,
    )

    second_payload = make_booking_payload(
        staff_id=staff["id"],
        service_id=service["id"],
        starts_at="2030-01-10T10:15:00",
    )

    second_response = client.post(
        "/bookings",
        json=second_payload,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409
    assert second_response.json() == {
        "detail": "Staff member is already booked during this time"
    }

def test_allow_booking_when_previous_booking_ends():
    staff, service = create_booking_requirements()

    first_payload = make_booking_payload(
        staff_id=staff["id"],
        service_id=service["id"],
        starts_at="2030-01-10T10:00:00",
    )

    second_payload = make_booking_payload(
        staff_id=staff["id"],
        service_id=service["id"],
        starts_at="2030-01-10T10:30:00",
    )

    first_response = client.post(
        "/bookings",
        json=first_payload,
    )

    second_response = client.post(
        "/bookings",
        json=second_payload,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 201

def test_reject_booking_outside_availability():
    staff, service = create_booking_requirements()

    payload = make_booking_payload(
        staff_id=staff["id"],
        service_id=service["id"],
        starts_at="2030-01-10T16:45:00",
    )

    response = client.post(
        "/bookings",
        json=payload,
    )

    assert response.status_code == 422
    assert response.json() == {
        "detail": "Booking is outside the staff member's availability"
    }

def test_cancelled_booking_time_can_be_rebooked():
    staff, service = create_booking_requirements()

    payload = make_booking_payload(
        staff_id=staff["id"],
        service_id=service["id"],
        starts_at="2030-01-10T11:00:00",
    )

    booking_response = client.post(
        "/bookings",
        json=payload,
    )

    booking = booking_response.json()

    cancel_response = client.post(
        f"/bookings/{booking['id']}/cancel"
    )

    rebooking_response = client.post(
        "/bookings",
        json=payload,
    )

    assert booking_response.status_code == 201
    assert cancel_response.status_code == 200
    assert cancel_response.json()["status"] == "cancelled"
    assert rebooking_response.status_code == 201