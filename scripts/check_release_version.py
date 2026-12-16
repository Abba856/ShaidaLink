"""Ensure a release tag matches the package version in pyproject.toml."""

import os
import tomllib
from pathlib import Path


def main() -> int:
    project_file = Path(__file__).resolve().parents[1] / "pyproject.toml"
    with project_file.open("rb") as stream:
        version = tomllib.load(stream)["project"]["version"]

    tag = os.environ.get("TAG", "")
    if tag != f"v{version}":
        raise SystemExit(f"Release tag {tag!r} does not match project version v{version}.")

    print(f"Building ShaidaLink version {version} from tag {tag}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
