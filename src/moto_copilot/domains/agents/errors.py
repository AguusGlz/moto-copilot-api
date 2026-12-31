from moto_copilot.shared.http.errors import AppError


class ScopeCheckUnavailable(AppError):
    def __init__(self) -> None:
        super().__init__("SCOPE_CHECK_UNAVAILABLE", "No se pudo revisar el tema del mensaje", 503)
