"""Run Python modules or external checks in a 450 MB Windows job."""
import os
import runpy
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from tools.research.reg30.common import limit_memory

limit_memory()
os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", NUMEXPR_NUM_THREADS="1",
                  GOMAXPROCS="2", GOMEMLIMIT="100MiB", GOGC="10", RAYON_NUM_THREADS="1")
mode = sys.argv.pop(1)
if mode == "--exec":
    raise SystemExit(subprocess.call(sys.argv[1:]))
runpy.run_module(mode, run_name="__main__", alter_sys=True)
