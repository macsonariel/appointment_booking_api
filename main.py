
from fastapi import FastAPI

from database import Base, engine


from routers.services import router as services_router
from routers.staff import router as staff_router
from routers.bookings import router as bookings_router

Base.metadata.create_all(bind=engine)
app = FastAPI()

app.include_router(services_router)
app.include_router(staff_router)
app.include_router(bookings_router)


@app.get("/")
def read_root():
    return {"message": "Appointment Booking API is running"}