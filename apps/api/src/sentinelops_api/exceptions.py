class ServiceAlreadyExistsError(Exception):
    """Raised when a service name conflicts with an existing service."""

    def __init__(self, name: str) -> None:
        super().__init__(f"A service named '{name}' already exists.")
        self.name = name
