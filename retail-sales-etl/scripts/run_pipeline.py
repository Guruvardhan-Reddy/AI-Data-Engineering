import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
sys.path.insert(0, str(SRC_DIR))

from retail_etl.orchestration.pipeline import main  # noqa: E402

if __name__ == "__main__":
    main()
