from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from eval_routes import router as eval_router


app = FastAPI(
    title="NDR Rescue AI",
    description="AI-powered failed delivery resolution system",
    version="1.0.0"
)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    request: Request,
    exc: RequestValidationError
):

    # Do not echo sensitive request values.
    return JSONResponse(
        status_code=422,
        content={
            "detail": "Invalid request data."
        }
    )


app.include_router(eval_router)


@app.get("/")
def home():

    return {
        "project": "NDR Rescue AI",
        "message": "Backend is running successfully"
    }


@app.get("/health")
def health_check():

    return {
        "status": "healthy"
    }


# AUTOMATIC REMINDER SCHEDULER

import asyncio
from contextlib import suppress
from reminder_scheduler import reminder_scheduler


@app.on_event("startup")
async def start_reminder_scheduler():

    app.state.reminder_task = asyncio.create_task(
        reminder_scheduler()
    )


@app.on_event("shutdown")
async def stop_reminder_scheduler():

    task = getattr(
        app.state,
        "reminder_task",
        None
    )

    if task is not None:

        task.cancel()

        with suppress(asyncio.CancelledError):
            await task

