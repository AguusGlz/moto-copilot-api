from moto_copilot.shared.http.errors import AppError


class ScopeCheckUnavailable(AppError):
    def __init__(self) -> None:
        super().__init__(
            "SCOPE_CHECK_UNAVAILABLE", "The topic of the message could not be checked", 503
        )
