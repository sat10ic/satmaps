"""Run a Python module within the REG30 memory ceiling: bounded.py pytest ..."""
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from tools.research.reg30.common import limit_memory

limit_memory()
module = sys.argv.pop(1)
runpy.run_module(module, run_name="__main__", alter_sys=True)
