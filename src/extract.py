
"""Read the five CRM source extracts without modifying them."""

import logging
from pathlib import Path

import pandas as pd

from src.config import DATASETS, RAW_DATA_DIR

logger = logging.getLogger(__name__)


def extract_data(data_dir=None) -> dict[str, pd.DataFrame]:
    """Load every required CSV as text, logging its extracted row count."""
    source_dir = Path(data_dir) if data_dir is not None else RAW_DATA_DIR
    data = {}

    for name, filename in DATASETS.items():
        file_path = source_dir / filename
        if not file_path.is_file():
            raise FileNotFoundError(f"Required source file not found: {file_path}")

        frame = pd.read_csv(file_path, dtype="string", keep_default_na=False)
        data[name] = frame
        logger.info("%s: %d rows extracted", name, len(frame))

    return data


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    extract_data()
