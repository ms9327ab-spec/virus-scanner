import sqlite3
import os
from typing import List, Dict, Any, Tuple, Optional

class DatabaseManager:
    """Manages SQLite database connections and queries for LiteGuard."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        self._initialize_db()

    def _get_connection(self) -> sqlite3.Connection:
        """Returns a connection to the SQLite database."""
        # Ensure database directory exists
        db_dir = os.path.dirname(self.db_path)
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Return dict-like rows
        return conn

    def _initialize_db(self) -> None:
        """Initializes tables in the SQLite database if they do not exist."""
        queries = [
            """
            CREATE TABLE IF NOT EXISTS scan_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scan_type TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                total_files INTEGER NOT NULL,
                clean_files INTEGER NOT NULL,
                suspicious_files INTEGER NOT NULL,
                infected_files INTEGER NOT NULL,
                duration REAL NOT NULL,
                average_speed REAL NOT NULL
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date_time TEXT NOT NULL,
                report_type TEXT NOT NULL,
                file_path TEXT NOT NULL,
                total_files INTEGER NOT NULL,
                result_summary TEXT NOT NULL
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS quarantine (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                original_name TEXT NOT NULL,
                original_path TEXT NOT NULL,
                quarantine_name TEXT NOT NULL,
                quarantine_path TEXT NOT NULL,
                file_size INTEGER NOT NULL,
                sha256 TEXT NOT NULL,
                detected_as TEXT NOT NULL,
                quarantined_at TEXT NOT NULL
            );
            """
        ]
        with self._get_connection() as conn:
            cursor = conn.cursor()
            for query in queries:
                cursor.execute(query)
            conn.commit()

    # --- SCAN HISTORY METHODS ---
    def insert_scan_history(self, scan_type: str, start_time: str, end_time: str, 
                            total_files: int, clean_files: int, suspicious_files: int, 
                            infected_files: int, duration: float, average_speed: float) -> int:
        """Logs a scan session in the history table."""
        query = """
            INSERT INTO scan_history (
                scan_type, start_time, end_time, total_files, clean_files, 
                suspicious_files, infected_files, duration, average_speed
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, (scan_type, start_time, end_time, total_files, 
                                   clean_files, suspicious_files, infected_files, 
                                   duration, average_speed))
            conn.commit()
            return cursor.lastrowid or 0

    def get_scan_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Retrieves scan history logs up to limit, sorted by newest first."""
        query = "SELECT * FROM scan_history ORDER BY id DESC LIMIT ?"
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, (limit,))
            return [dict(row) for row in cursor.fetchall()]

    def get_aggregate_stats(self) -> Dict[str, Any]:
        """Calculates dashboard statistics from scan history."""
        query = """
            SELECT 
                SUM(total_files) as total_scanned,
                SUM(clean_files) as total_clean,
                SUM(suspicious_files) as total_suspicious,
                SUM(infected_files) as total_infected,
                MAX(end_time) as last_scan_time,
                AVG(average_speed) as avg_speed
            FROM scan_history
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query)
            row = cursor.fetchone()
            if row and row["total_scanned"] is not None:
                return {
                    "total_files": row["total_scanned"],
                    "clean_files": row["total_clean"],
                    "suspicious_files": row["total_suspicious"],
                    "infected_files": row["total_infected"],
                    "last_scan_time": row["last_scan_time"],
                    "avg_scan_speed": round(row["avg_speed"], 2) if row["avg_speed"] else 0.0
                }
            return {
                "total_files": 0,
                "clean_files": 0,
                "suspicious_files": 0,
                "infected_files": 0,
                "last_scan_time": "Never",
                "avg_scan_speed": 0.0
            }

    # --- REPORTS METHODS ---
    def insert_report(self, date_time: str, report_type: str, file_path: str, 
                      total_files: int, result_summary: str) -> int:
        """Saves generated report information."""
        query = """
            INSERT INTO reports (date_time, report_type, file_path, total_files, result_summary)
            VALUES (?, ?, ?, ?, ?)
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, (date_time, report_type, file_path, total_files, result_summary))
            conn.commit()
            return cursor.lastrowid or 0

    def get_reports(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Retrieves reports list, sorted by newest first."""
        query = "SELECT * FROM reports ORDER BY id DESC LIMIT ?"
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, (limit,))
            return [dict(row) for row in cursor.fetchall()]

    def delete_report(self, report_id: int) -> bool:
        """Deletes a report entry from the database."""
        query = "DELETE FROM reports WHERE id = ?"
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, (report_id,))
            conn.commit()
            return cursor.rowcount > 0

    # --- QUARANTINE METHODS ---
    def insert_quarantine(self, original_name: str, original_path: str, 
                          quarantine_name: str, quarantine_path: str, 
                          file_size: int, sha256: str, detected_as: str, 
                          quarantined_at: str) -> int:
        """Logs quarantined file details."""
        query = """
            INSERT INTO quarantine (
                original_name, original_path, quarantine_name, quarantine_path, 
                file_size, sha256, detected_as, quarantined_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, (original_name, original_path, quarantine_name, 
                                   quarantine_path, file_size, sha256, detected_as, 
                                   quarantined_at))
            conn.commit()
            return cursor.lastrowid or 0

    def get_quarantine_items(self) -> List[Dict[str, Any]]:
        """Retrieves all items in quarantine."""
        query = "SELECT * FROM quarantine ORDER BY id DESC"
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query)
            return [dict(row) for row in cursor.fetchall()]

    def remove_quarantine_item(self, item_id: int) -> Optional[Dict[str, Any]]:
        """Deletes a quarantine entry from database and returns its paths."""
        query_select = "SELECT * FROM quarantine WHERE id = ?"
        query_delete = "DELETE FROM quarantine WHERE id = ?"
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query_select, (item_id,))
            row = cursor.fetchone()
            if row:
                item = dict(row)
                cursor.execute(query_delete, (item_id,))
                conn.commit()
                return item
            return None
