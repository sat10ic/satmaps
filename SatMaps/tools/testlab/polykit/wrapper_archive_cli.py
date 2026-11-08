"""Direct Windows/Python entry point with the repository root explicitly trusted."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from tools.testlab.polykit.wrapper_archive import main


if __name__ == '__main__':
    raise SystemExit(main())
