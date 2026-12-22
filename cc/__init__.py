import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; BASE = ROOT / "base"
sys.dont_write_bytecode = True; sys.path.insert(0, str(BASE)); os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("HF_HUB_OFFLINE", "1")
