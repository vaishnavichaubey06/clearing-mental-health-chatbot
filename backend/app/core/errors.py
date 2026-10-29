
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(HTTPException)
    async def http_exception_handler(
        request: Request, exc: HTTPException
    ) -> JSONResponse:
        if isinstance(exc.detail, str):
            message = exc.detail
        else:
            message = "Request failed."

        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"message": message}},
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        errors = exc.errors()
        first_error = errors[0] if errors else {}
        field = first_error.get("loc", ())
        field_name = field[-1] if field else None

        if field_name == "email":
            message = "Please enter a valid email address."
        elif field_name == "password":
            message = "Please check your password."
        elif field_name == "name":
            message = "Please enter a valid name."
        else:
            message = "Please check your input and try again."

        return JSONResponse(
            status_code=422,
            content={"error": {"message": message}},
        )
