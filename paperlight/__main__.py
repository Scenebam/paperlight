"""python -m paperlight script.txt out/"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # the engine's files call each other by their plain names
import make

if __name__ == "__main__": make.main()
