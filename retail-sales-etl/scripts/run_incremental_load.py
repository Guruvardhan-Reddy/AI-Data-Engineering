import sys
from pathlib import Path

project_root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project_root / "src"))

from retail_etl.loading.incremental_loader import main  # noqa: E402

if __name__ == "__main__":
    main()
