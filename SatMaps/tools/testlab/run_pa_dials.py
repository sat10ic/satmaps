"""Launcher: python tools/testlab/run_pa_dials.py {freeze|audit|checks|behaviour|smoke}  (see pa_dials/cli.py)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pa_dials.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
