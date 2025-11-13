import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.db import Base, engine, SessionLocal
from app.models import *
from app.routers import auth_router, booking_router, admin_router, admin_auth_router, user_auth_router
from app.crud import init_seats
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")

templates = Jinja2Templates(directory="app/templates")

app.add_middleware(SessionMiddleware, secret_key="supersecretkey")

# include routers
app.include_router(auth_router.router, prefix="")
app.include_router(booking_router.router, prefix="")
app.include_router(admin_router.router, prefix="")
app.include_router(admin_auth_router.router, prefix="")
app.include_router(user_auth_router.router, prefix="")

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

# create tables and init seats on startup
@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    init_seats(db)
    db.close()


@app.get("/health")
def health():
    return {"status": "ok"}

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
