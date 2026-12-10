class AppError(Exception):
    status_code = 400
    code = "app_error"

    def __init__(self, message: str, *, status_code: int | None = None, code: str | None = None):
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code
        if code is not None:
            self.code = code


class NotConnectedError(AppError):
    status_code = 409
    code = "drive_not_connected"


class ConfigurationError(AppError):
    status_code = 503
    code = "not_configured"


class InvalidStateError(AppError):
    status_code = 400
    code = "invalid_oauth_state"


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"


class ValidationError(AppError):
    status_code = 422
    code = "validation_error"


class RateLimitedError(AppError):
    status_code = 429
    code = "rate_limited"
