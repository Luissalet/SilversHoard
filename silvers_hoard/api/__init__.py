from .pixelfx import router as pixelfx_router
from .ui import router as ui_router

ROUTERS = [ui_router, pixelfx_router]   # /api/agent/* is added by main.py, with the proposals
