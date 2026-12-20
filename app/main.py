from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

import logging
import os

from .config import DEV_SECRET, settings
from .database import Base, SessionLocal, engine
from .routers import agents, auth, favorites, misc, mortgage, neighborhoods, properties
from .seed import seed

# Optional: set FRONTEND_DIST to the frontend's built `dist` folder to serve the site from this API too.
_dist_env = os.getenv("FRONTEND_DIST", "").strip()
DIST = Path(_dist_env).expanduser().resolve() if _dist_env else None


@asynccontextmanager
async def lifespan(_: FastAPI):
    if settings.secret_key == DEV_SECRET:
        logging.getLogger("uvicorn.error").warning("Using the insecure development SECRET_KEY. Set SECRET_KEY in production.")
    from .migrations import ensure_coordinate_columns
    ensure_coordinate_columns(engine)
    Base.metadata.create_all(engine)
    if settings.seed_on_startup:
        with SessionLocal() as db:
            seed(db)
    yield


app = FastAPI(
    title="HomeFind API",
    version="1.0.0",
    description=(
        "REST API for property search, saved homes, agents, neighborhoods, and mortgage estimates.\n\n"
        "All API routes are under `/api`. Start with `GET /api/health`, then explore the groups below. "
        "Register or log in with `/api/auth/register` or `/api/auth/login` to receive a JWT. "
        "For protected endpoints, click **Authorize** and enter the token as `Bearer <token>`. "
        "Property search and agent contact also work without authentication.\n\n"
        "Mortgage rates and pre-approval results are estimates, not lender offers or decisions."
    ),
    openapi_tags=[
        {"name": "misc", "description": "Health check and email subscription."},
        {"name": "auth", "description": "Create an account, obtain a JWT, and inspect the signed-in user."},
        {"name": "properties", "description": "Search, filter, and discover property listings."},
        {"name": "favorites", "description": "Manage saved properties. Requires a Bearer token."},
        {"name": "agents", "description": "Browse agents and submit contact inquiries."},
        {"name": "neighborhoods", "description": "Search neighborhood profiles and statistics."},
        {"name": "mortgage", "description": "View illustrative rates and calculate affordability or payments."},
    ],
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=False,          # JWT travels in the Authorization header, not cookies
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in (misc.router, auth.router, properties.router, favorites.router,
          agents.router, neighborhoods.router, mortgage.router):
    app.include_router(r, prefix="/api")


# Serve the built React app from the same process (only when FRONTEND_DIST is set).
if DIST and DIST.is_dir():
    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            raise HTTPException(404, "Not found")
        target = (DIST / path).resolve()
        if path and target.is_file() and DIST.resolve() in target.parents:
            return FileResponse(target)
        return FileResponse(DIST / "index.html")
