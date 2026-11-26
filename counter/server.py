import traceback
from fastapi import FastAPI, Query, Request
from fastapi.responses import JSONResponse

from counter.counter import CounterError, VisitCounter


def create_app(counter: VisitCounter, debug: bool = False) -> FastAPI:
    """Создать FastAPI-приложение с ресурсами /hit и /stats"""
    app = FastAPI(title="Visit Counter")

    @app.exception_handler(CounterError)
    def handle_counter_error(_: Request, exc: CounterError) -> JSONResponse:
        return JSONResponse(status_code=400, content={"error": str(exc)}) # Bad Request

    @app.exception_handler(Exception)
    def handle_unexpected_error(_: Request, exc: Exception) -> JSONResponse:
        if debug:
            traceback.print_exception(type(exc), exc, exc.__traceback__)
        return JSONResponse(status_code=500, content={"error": "Внутренняя ошибка сервера"})

    def get_ip(request: Request) -> str:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()
        return request.client.host if request.client else "unknown"

    @app.api_route("/hit", methods=["GET", "POST"])
    def hit(request: Request, visitor_id: str | None = Query(default=None)):
        uid = visitor_id if visitor_id is not None else get_ip(request)
        return counter.hit(uid)

    @app.get("/stats")
    def stats(date: str | None = Query(default=None)):
        return counter.stats(statistics_date=date)

    return app
