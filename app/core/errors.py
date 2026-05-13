from typing import Any


class ApiError(Exception):
    def __init__(self, message: str, code: str = "API_ERROR", status_code: int = 400, details: Any | None = None) -> None:
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details
        super().__init__(message)


class ValidationError(ApiError):
    def __init__(self, message: str, details: Any | None = None) -> None:
        super().__init__(message, code="VALIDATION_ERROR", status_code=422, details=details)


class AuthenticationError(ApiError):
    def __init__(self, message: str = "Invalid authentication credentials") -> None:
        super().__init__(message, code="AUTHENTICATION_ERROR", status_code=401)


class AuthorizationError(ApiError):
    def __init__(self, message: str = "Access denied") -> None:
        super().__init__(message, code="AUTHORIZATION_ERROR", status_code=403)


class ComplianceViolationError(ApiError):
    def __init__(self, message: str = "Blocked action or policy violation") -> None:
        super().__init__(message, code="COMPLIANCE_VIOLATION", status_code=403)


class ConsentValidationError(ApiError):
    def __init__(self, message: str = "Consent validation failed") -> None:
        super().__init__(message, code="CONSENT_VALIDATION_ERROR", status_code=400)


class TenantAccessDeniedError(ApiError):
    def __init__(self, message: str = "Tenant access denied") -> None:
        super().__init__(message, code="TENANT_ACCESS_DENIED", status_code=403)


class IdempotencyConflictError(ApiError):
    def __init__(self, message: str = "Idempotency conflict") -> None:
        super().__init__(message, code="IDEMPOTENCY_CONFLICT", status_code=409)


class MissingIdempotencyKeyError(ApiError):
    def __init__(self, message: str = "Missing X-Idempotency-Key") -> None:
        super().__init__(message, code="MISSING_IDEMPOTENCY_KEY", status_code=400)


class RateLimitExceededError(ApiError):
    def __init__(self, message: str = "Rate limit exceeded") -> None:
        super().__init__(message, code="RATE_LIMIT_EXCEEDED", status_code=429)


class PolicyViolationError(ApiError):
    def __init__(self, message: str = "Tenant policy violation") -> None:
        super().__init__(message, code="POLICY_VIOLATION", status_code=403)
