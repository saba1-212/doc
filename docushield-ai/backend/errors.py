"""Application-specific errors returned to clients as structured JSON."""


class AppError(Exception):
    status_code = 400

    def __init__(self, message, code="bad_request", status_code=None, details=None):
        super().__init__(message)
        self.message = message
        self.code = code
        if status_code is not None:
            self.status_code = status_code
        self.details = details

    def to_dict(self):
        body = {"error": self.message, "code": self.code}
        if self.details:
            body["details"] = self.details
        return body


class ValidationError(AppError):
    def __init__(self, message, code="validation_error", details=None):
        super().__init__(message, code=code, status_code=400, details=details)


class NotFoundError(AppError):
    def __init__(self, message="Resource not found", code="not_found"):
        super().__init__(message, code=code, status_code=404)


class InsufficientTextError(AppError):
    def __init__(self, message, code="insufficient_text"):
        super().__init__(message, code=code, status_code=422)
