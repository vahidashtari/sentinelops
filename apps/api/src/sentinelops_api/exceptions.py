class ServiceAlreadyExistsError(Exception):
    """Raised when a service name conflicts with an existing service."""

    def __init__(self, name: str) -> None:
        super().__init__(f"A service named '{name}' already exists.")
        self.name = name


class UnsafeTargetError(Exception):
    """Raised before a health check attempts a non-public network target."""

    def __init__(self) -> None:
        super().__init__("Service target must resolve only to public IP addresses.")


class ServiceNotFoundError(Exception):
    """Raised when a service disappears before a monitoring write completes."""

    def __init__(self) -> None:
        super().__init__("Service not found.")
