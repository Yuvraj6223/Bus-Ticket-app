from fastapi import APIRouter, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from starlette.status import HTTP_303_SEE_OTHER

templates = Jinja2Templates(directory="app/templates")
router = APIRouter()

# Hardcoded admin credentials (you can move to .env later)
ADMIN_USER = "admin"
ADMIN_PASS = "admin123"


@router.get("/admin/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse("admin_login.html", {"request": request})


@router.post("/admin/login")
def login(request: Request, username: str = Form(...), password: str = Form(...)):
    if username == ADMIN_USER and password == ADMIN_PASS:
        request.session["admin_logged_in"] = True
        return RedirectResponse(url="/admin", status_code=HTTP_303_SEE_OTHER)
    return templates.TemplateResponse(
        "admin_login.html", {"request": request, "error": "Invalid credentials"}
    )


@router.get("/admin/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/admin/login", status_code=HTTP_303_SEE_OTHER)
