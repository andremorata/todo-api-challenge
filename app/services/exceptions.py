class DomainError(Exception):
    """Base class for service-layer errors."""


class NotFoundError(DomainError):
    pass


class ConflictError(DomainError):
    """Raised when a request violates a business rule (e.g. invalid state transition)."""


class PayloadTooLargeError(DomainError):
    """Raised when an uploaded file exceeds the configured size limit."""


class UnsupportedMediaTypeError(DomainError):
    """Raised when an uploaded file's content type is not in the allowlist."""
