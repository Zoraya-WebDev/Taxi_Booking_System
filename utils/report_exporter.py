"""
File name: report_exporter.py
Project name: Taxi_Booking _System
Description: Utility aly for exporting tabular reports, 
             revenue analytics, and audit logs to UTF-8 CSV files.
"""
# Standard library: Write properly escaped RFC-4180 compliant CSV rows
import csv

# Standard library: Generate timestamped filenames to prevent overwrites
from datetime import datetime

# Standard library: Create export directories and resolve file paths cleanly
from pathlib import Path

# Standard library: Accept any sequence/iterable of tabular row data
from typing import Iterable, Sequence

# Local configuration: Import default EXPORTS_DIR and BASE_DIR paths
import config

# Report Exporter Utility Class (OOP and File Persistence)
class ReportExporter:
    """ Stateless utility class for writing tabular records to CSV files."""
    @staticmethod
    def get_exports_dir() -> Path:
        configured_dir = getattr(
            config,
            "EXPORTS_DIR",
            getattr(config, "EXPORT_DIR", Path(config.BASE_DIR) / "exports"),
        )
        exports_dir = Path(configured_dir).resolve()
        exports_dir.mkdir(parents=True, exist_ok=True)
        return exports_dir
        
    @staticmethod
    def export_to_csv(
        headers: Sequence[str],
        rows: Iterable[Sequence[object]],
        filepath: str | None = None,
        prefix: str = "tbs_report",
    ) -> str:
        """
        Writes headers and rows to a UTF-8 CSV file and returns the saved file path.
        If filepath is omitted, automatically saves inside config.EXPORT_DIR with a timestamp.

        Args:
            headers (Sequence[str]): List of column headers for the CSV file.
            rows (Iterable[Sequence[object]]): Iterable of row data, where each row is a sequence  of cell values.
            filepath (str | None, optional): The path where the CSV file will be saved. If None, a path is generated automatically. Defaults to None.
            prefix (str, optional): Prefix for the generated CSV filename. Defaults to "tbs_report".

        Returns:
            str: The file path where the CSV was saved.
        """
        if not headers:
            raise ValueError("CSV export requires at least one column header.")
        
        exports_dir =Path(config.EXPORTS_DIR)
        exports_dir.mkdir(parents=True, exist_ok=True)
        # Resolve destination path and ensure parent directory exists
        if filepath is None:
            # Append timestamp (YYYYMMDD_HHMMSS) so consecutive exports stay unique
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            target_path = exports_dir / f"{prefix}_{timestamp}.csv"
        else:
            candidate=Path(filepath)
            # Routes bare filenames (e.g., "audit.csv") into config.EXPORTS_DIR
            if candidate.parent == Path("."):
                target_path = exports_dir / candidate.name
            else:
                target_path = candidate
                target_path.parent.mkdir(parents=True, exist_ok=True)
        # newline="" is required by Python's csv module on Windows to prevent
        # extra blank lines between rows
        with target_path.open(mode="w", newline="", encoding="utf-8") as csv_file:
            writer = csv.writer(csv_file)
            writer.writerow(list(headers))
            
            for row in rows:
                # Convert SQL NULL (None) values to blank cells for clean Excel viewing
                sanitized_row = [cell if cell is not None else "" for cell in row]
                writer.writerow(sanitized_row)
        return str(target_path)
