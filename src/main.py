"""Command-line entry point for the complete CRM lifecycle ETL snapshot."""

import argparse
import logging
from pathlib import Path

from src.config import (
    ANALYTICS_SQL_PATH,
    AS_OF_DATE,
    DATABASE_PATH,
    OUTPUT_DIR,
    RAW_DATA_DIR,
    RULES_VERSION,
)
from src.extract import extract_data
from src.load import load_database, write_analytics, write_team_queues
from src.routing import route_leads
from src.scoring import score_leads
from src.transform import transform_data
from src.validate import validate_data

logger = logging.getLogger(__name__)


def run_pipeline(
    data_dir=RAW_DATA_DIR,
    output_dir=OUTPUT_DIR,
    db_path=None,
    as_of_date: str = AS_OF_DATE,
) -> dict:
    """Run extraction through output generation using a fixed as-of date."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    log_path = out / "pipeline.log"
    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    root_logger.addHandler(file_handler)
    selected_db = Path(db_path) if db_path is not None else out / DATABASE_PATH.name
    logger.info("Pipeline started; as_of_date=%s; rules_version=%s", as_of_date, RULES_VERSION)

    try:
        extracted = extract_data(data_dir)
        for name, frame in extracted.items():
            logger.info("%s: extracted rows=%d", name, len(frame))

        transformed = transform_data(extracted)
        for name, frame in transformed.items():
            logger.info("%s: transformed rows=%d", name, len(frame))

        valid, quarantine = validate_data(transformed, as_of_date=as_of_date)
        quarantine.to_csv(out / "quarantine.csv", index=False)
        for name, frame in valid.items():
            logger.info("%s: valid rows=%d", name, len(frame))
        logger.info("Quarantined rows=%d", len(quarantine))

        valid["leads"] = score_leads(
            valid["leads"], valid["activities"], valid["opportunities"], as_of_date
        )
        valid["leads"] = route_leads(
            valid["leads"],
            valid["opportunities"],
            valid["orders"],
            valid["tickets"],
            as_of_date,
        )
        queues = write_team_queues(valid["leads"], out)
        loaded = load_database(valid, selected_db, RULES_VERSION)
        results = write_analytics(selected_db, out, ANALYTICS_SQL_PATH)

        summary = {
            "as_of_date": as_of_date,
            "extracted": {name: len(frame) for name, frame in extracted.items()},
            "transformed": {name: len(frame) for name, frame in transformed.items()},
            "valid": {name: len(frame) for name, frame in valid.items()},
            "quarantined": len(quarantine),
            "loaded": loaded,
            "team_queues": queues,
            "analytics": {name: len(frame) for name, frame in results.items()},
        }
        logger.info("Pipeline completed successfully; summary=%s", summary)
        return summary
    except Exception:
        logger.exception("Pipeline failed")
        raise
    finally:
        root_logger.removeHandler(file_handler)
        file_handler.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Furnishka CRM lifecycle ETL.")
    parser.add_argument("--data-dir", type=Path, default=RAW_DATA_DIR)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    parser.add_argument("--db-path", type=Path, default=None)
    parser.add_argument("--as-of-date", default=AS_OF_DATE)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    run_pipeline(args.data_dir, args.output_dir, args.db_path, args.as_of_date)


if __name__ == "__main__":
    main()
