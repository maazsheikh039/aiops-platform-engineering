import os
import pathlib

os.environ.setdefault("MODEL_DIR", str(pathlib.Path(__file__).resolve().parents[1] / "model"))
