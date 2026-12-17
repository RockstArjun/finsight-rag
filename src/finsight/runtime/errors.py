"""Runtime errors that the API layer maps to HTTP responses."""


class RunStorageError(RuntimeError):
    """The durable run store could not be reached or rejected an operation."""
