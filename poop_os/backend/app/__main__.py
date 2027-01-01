import sys
from pathlib import Path

# Local launch from backend/ uses the same relay module as the Docker image.
if (Path(__file__).resolve().parents[2] / "relay/server.py").is_file():
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from .runtime import main

if __name__ == "__main__":
    main()
