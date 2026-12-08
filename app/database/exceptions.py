class DatabaseNotConfiguredError(RuntimeError):
    """Raised when a database operation is requested without DATABASE_URL."""


class DatabaseUnavailableError(RuntimeError):
    """Raised when the configured database cannot be reached."""
