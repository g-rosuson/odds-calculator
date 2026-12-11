"""Application factory, API mount, and error handlers."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api.routes.predictions import router as predictions_router
from app.api.schemas.errors import ErrorBody, ErrorCode, ErrorDetail
from app.config import get_settings, load_competitions
from app.predictions.dixon_coles import FitFailedError, NoFinishedMatchesError
from app.services.prediction_service import (
    InsufficientHistoryError,
    InvalidParametersError,
    ModelUnavailableError,
    NotFoundError,
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_application: FastAPI) -> AsyncIterator[None]:
    """Start without a published artifact and keep serving price requests."""
    settings = get_settings()
    load_competitions(settings.competitions_file)
    yield


def create_app() -> FastAPI:
    """Build the FastAPI application mounted at /api/v1."""
    application = FastAPI(lifespan=lifespan)
    application.include_router(predictions_router, prefix="/api/v1")
    _register_exception_handlers(application)
    return application


def _error_response(status_code: int, code: ErrorCode, message: str) -> JSONResponse:
    body = ErrorBody(detail=ErrorDetail(code=code, message=message))
    return JSONResponse(status_code=status_code, content=body.model_dump())


def _register_exception_handlers(application: FastAPI) -> None:
    @application.exception_handler(InvalidParametersError)
    def invalid_parameters(
        _request: Request, exc: InvalidParametersError
    ) -> JSONResponse:
        return _error_response(400, "invalid_parameters", str(exc))

    @application.exception_handler(NotFoundError)
    def not_found(_request: Request, exc: NotFoundError) -> JSONResponse:
        return _error_response(404, "not_found", str(exc))

    @application.exception_handler(InsufficientHistoryError)
    def insufficient_history(
        _request: Request, exc: InsufficientHistoryError
    ) -> JSONResponse:
        return _error_response(422, "insufficient_history", str(exc))

    @application.exception_handler(ModelUnavailableError)
    def model_unavailable(
        _request: Request, exc: ModelUnavailableError
    ) -> JSONResponse:
        return _error_response(503, "model_unavailable", str(exc))

    @application.exception_handler(FitFailedError)
    def fit_failed(_request: Request, exc: FitFailedError) -> JSONResponse:
        return _error_response(500, "internal_error", str(exc))

    @application.exception_handler(NoFinishedMatchesError)
    def no_finished_matches(
        _request: Request, exc: NoFinishedMatchesError
    ) -> JSONResponse:
        return _error_response(500, "internal_error", str(exc))

    @application.exception_handler(RequestValidationError)
    def malformed_parameters(
        _request: Request, _exc: RequestValidationError
    ) -> JSONResponse:
        return _error_response(
            400,
            "invalid_parameters",
            "Request parameters are invalid.",
        )

    @application.exception_handler(Exception)
    def unhandled(_request: Request, _exc: Exception) -> JSONResponse:
        logger.exception("Unhandled error")
        return _error_response(
            500,
            "internal_error",
            "The request could not be completed.",
        )


app = create_app()
