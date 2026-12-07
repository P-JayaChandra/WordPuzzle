"""Keep Puzzle Lab's standard-library tests independent of Flask installation."""
from pathlib import Path
import sys
import types

if "app" not in sys.modules:
    package = types.ModuleType("app")
    package.__path__ = [str(Path(__file__).resolve().parents[3] / "app")]
    package.__package__ = "app"
    sys.modules["app"] = package
