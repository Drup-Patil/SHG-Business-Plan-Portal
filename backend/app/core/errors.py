"""Bilingual error responses: {"code", "message_en", "message_mr"}."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class AppError(Exception):
    def __init__(self, code: str, message_en: str, message_mr: str, status_code: int = 400):
        self.code = code
        self.message_en = message_en
        self.message_mr = message_mr
        self.status_code = status_code


def unauthorized() -> AppError:
    return AppError("UNAUTHORIZED", "Please log in again.", "कृपया पुन्हा लॉगिन करा.", 401)


def forbidden() -> AppError:
    return AppError(
        "FORBIDDEN", "You do not have access to this.", "तुम्हाला याची परवानगी नाही.", 403
    )


def not_found() -> AppError:
    return AppError("NOT_FOUND", "Not found.", "माहिती सापडली नाही.", 404)


def _body(code: str, en: str, mr: str, **extra) -> dict:
    return {"code": code, "message_en": en, "message_mr": mr, **extra}


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error(_: Request, exc: AppError):
        return JSONResponse(
            status_code=exc.status_code, content=_body(exc.code, exc.message_en, exc.message_mr)
        )

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError):
        return JSONResponse(
            status_code=422,
            content=_body(
                "VALIDATION_ERROR",
                "Some fields are missing or wrong.",
                "काही माहिती चुकीची आहे किंवा भरलेली नाही.",
                # ctx may hold the raw exception object, which is not JSON-serialisable.
                errors=[{k: v for k, v in e.items() if k != "ctx"} for e in exc.errors()],
            ),
        )
