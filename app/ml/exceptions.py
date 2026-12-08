class ModelInfrastructureError(RuntimeError):
    """Base error for model registry and loading failures."""


class ArtifactNotFoundError(ModelInfrastructureError):
    """Raised when a registered artifact is not available locally."""


class ArtifactIntegrityError(ModelInfrastructureError):
    """Raised when an artifact does not match its recorded size or checksum."""


class ModelLoadError(ModelInfrastructureError):
    """Raised when a lazy model factory cannot initialize a model."""
