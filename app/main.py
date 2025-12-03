import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.db import Base, engine, SessionLocal
from app.models import *
from app.routers import auth_router, booking_router, admin_router, user_profile_router, general_pages_router, driver_router
from app.crud import init_seats
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, Response
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

app = FastAPI()


# Disable caching on all HTML pages
@app.middleware("http")
async def no_cache_middleware(request: Request, call_next):
    response: Response = await call_next(request)

    # Disable caching completely
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"

    return response
app.mount("/static", StaticFiles(directory="static"), name="static")

templates = Jinja2Templates(directory="app/templates")

app.add_middleware(SessionMiddleware, secret_key="supersecretkey")

# include routers
app.include_router(auth_router.router)
app.include_router(admin_router.router)
app.include_router(booking_router.router)
app.include_router(user_profile_router.router)
app.include_router(general_pages_router.router)
app.include_router(driver_router.router)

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
