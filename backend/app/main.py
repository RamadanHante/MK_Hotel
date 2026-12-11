import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .db import init_db
from .events import set_loop
from .routers import activities, auth, foods, orders, reports, ws


@asynccontextmanager
async def lifespan(app):
    init_db()
    set_loop(asyncio.get_running_loop())
    yield


app = FastAPI(title="Grand Aurelia Food Ordering", lifespan=lifespan)
for r in (auth, foods, orders, reports, activities, ws):
    app.include_router(r.router)


@app.get("/health")
def health():
    return {"ok": True}
