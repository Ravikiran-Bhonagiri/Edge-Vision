"""Edge Vision package for Raspberry Pi real-time detection system."""

from importlib import metadata


def get_version() -> str:
    """Return the package version if installed, otherwise '0.0.0'."""
    try:
        return metadata.version("edge_vision")
    except metadata.PackageNotFoundError:
        return "0.0.0"


__all__ = ["get_version"]
