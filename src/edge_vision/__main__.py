"""Module entrypoint for `python -m edge_vision`."""

from .cli import main

if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
