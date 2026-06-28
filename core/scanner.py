import os
import time
import json
import logging
import hashlib
import datetime
from concurrent.futures import ThreadPoolExecutor, Future
from typing import List, Dict, Any, Tuple, Callable, Optional, Set
import threading

from core.heuristic import HeuristicScanner
from core.quarantine import QuarantineManager
from database.db_manager import DatabaseManager

# Setup Logger
logger = logging.getLogger("LiteGuardScanner")
logger.setLevel(logging.INFO)

# Make sure logs directory exists
log_dir = "logs"
if not os.path.exists(log_dir):
    os.makedirs(log_dir, exist_ok=True)

log_handler = logging.FileHandler(os.path.join(log_dir, "scan.log"), encoding="utf-8")
log_handler.setFormatter(logging.Formatter("[%(asctime)s] [%(levelname)s] %(message)s"))
logger.addHandler(log_handler)

class Scanner:
    """Core scanning class. Supports single file and multi-threaded recursive directory scanning."""

    def __init__(self, db_manager: DatabaseManager, quarantine_manager: QuarantineManager, 
                 num_threads: int = 4, auto_quarantine: bool = True) -> None:
        self.db_manager = db_manager
        self.quarantine_manager = quarantine_manager
        self.num_threads = num_threads
        self.auto_quarantine = auto_quarantine
        
        self.heuristic_scanner = HeuristicScanner()
        self.signatures: Dict[str, str] = {}
        self._load_signatures()
        
        # Thread safety controls
        self.cancel_requested = False
        self._is_scanning = False
        self._scan_lock = threading.Lock()

    def _load_signatures(self) -> None:
        """Loads signature database from signatures.json file."""
        sig_path = os.path.join(os.path.dirname(__file__), "signatures.json")
        if os.path.exists(sig_path):
            try:
                with open(sig_path, "r", encoding="utf-8") as f:
                    self.signatures = json.load(f)
            except Exception as e:
                logger.error(f"Error loading signature database: {e}")
                self.signatures = {}
        else:
            logger.warning("Signatures database (signatures.json) not found. Initializing empty signatures.")
            self.signatures = {}

    @staticmethod
    def calculate_sha256(file_path: str) -> str:
        """Computes the SHA-256 hash of a file efficiently by reading in chunks."""
        sha256 = hashlib.sha256()
        try:
            with open(file_path, "rb") as f:
                while True:
                    chunk = f.read(65536)  # 64 KB chunks
                    if not chunk:
                        break
                    sha256.update(chunk)
            return sha256.hexdigest()
        except Exception:
            return ""

    def scan_single_file(self, file_path: str) -> Dict[str, Any]:
        """Scans a single file against signatures and heuristics.
        
        Returns:
            Dict[str, Any] containing scan details (status, hash, type, size, threats).
        """
        start_time = time.time()
        result = {
            "name": os.path.basename(file_path),
            "path": os.path.abspath(file_path),
            "size": 0,
            "type": "Unknown",
            "sha256": "",
            "status": "Clean",
            "threat_details": "",
            "duration": 0.0
        }

        if not os.path.exists(file_path) or os.path.isdir(file_path):
            result["status"] = "Error"
            result["threat_details"] = "File does not exist or is a directory"
            return result

        try:
            result["size"] = os.path.getsize(file_path)
            _, ext = os.path.splitext(file_path)
            result["type"] = ext.upper() if ext else "No Extension"
            
            # Compute SHA256
            sha256_val = self.calculate_sha256(file_path)
            result["sha256"] = sha256_val
            
            if not sha256_val:
                result["status"] = "Error"
                result["threat_details"] = "Permission denied or error calculating hash"
                return result

            # A. Signature Detection
            if sha256_val in self.signatures:
                result["status"] = "Infected"
                result["threat_details"] = self.signatures[sha256_val]
            else:
                # B. Heuristic Detection
                is_suspicious, reasons = self.heuristic_scanner.analyze(file_path)
                if is_suspicious:
                    result["status"] = "Suspicious"
                    result["threat_details"] = "; ".join(reasons)

            # Perform Auto Quarantine if flagged and enabled
            if self.auto_quarantine and result["status"] in ("Infected", "Suspicious"):
                quarantine_ok = self.quarantine_manager.quarantine_file(
                    file_path=file_path, 
                    sha256=sha256_val, 
                    detected_as=result["status"]
                )
                if quarantine_ok:
                    result["threat_details"] += " (Quarantined)"
                    logger.info(f"File quarantined: {file_path}")

        except Exception as e:
            result["status"] = "Error"
            result["threat_details"] = str(e)
            logger.error(f"Error scanning file {file_path}: {e}")

        result["duration"] = round(time.time() - start_time, 4)
        return result

    def _collect_files(self, root_dir: str) -> List[str]:
        """Recursively gathers all file paths under root_dir, skipping scanner folders."""
        file_paths = []
        exclude_dirs = {
            os.path.abspath(self.quarantine_manager.quarantine_dir),
            os.path.abspath(os.path.dirname(self.db_manager.db_path)),
            os.path.abspath("logs")
        }
        
        for root, dirs, files in os.walk(root_dir):
            # Prune directory walk to skip excluded folders
            abs_root = os.path.abspath(root)
            if any(abs_root.startswith(ex_dir) for ex_dir in exclude_dirs):
                dirs.clear()  # don't walk subdirectories of excluded directories
                continue

            for file in files:
                file_path = os.path.join(root, file)
                abs_file = os.path.abspath(file_path)
                # Skip database files or log files directly
                if abs_file.endswith(".db") or abs_file.endswith(".log") or "config.json" in file:
                    continue
                file_paths.append(file_path)
                
        return file_paths

    def scan_directory(self, folder_path: str, 
                       progress_callback: Callable[[Dict[str, Any]], None], 
                       finished_callback: Callable[[int, Dict[str, Any], List[Dict[str, Any]]], None]) -> None:
        """Launches a multi-threaded folder scan session in a background worker."""
        
        def worker_target():
            with self._scan_lock:
                if self._is_scanning:
                    return
                self._is_scanning = True
                self.cancel_requested = False

            start_time_iso = datetime.datetime.now().isoformat()
            start_epoch = time.time()
            
            logger.info(f"Scan Started. Target Folder: {folder_path}")
            
            # Progress initialization notification
            progress_callback({
                "phase": "indexing",
                "current_file": "Indexing files...",
                "scanned_count": 0,
                "total_count": 0,
                "infected_count": 0,
                "suspicious_count": 0,
                "clean_count": 0,
                "speed": 0.0
            })
            
            # 1. Collect Files
            files_to_scan = self._collect_files(folder_path)
            total_files = len(files_to_scan)
            
            scanned_count = 0
            infected_count = 0
            suspicious_count = 0
            clean_count = 0
            
            scan_results: List[Dict[str, Any]] = []
            
            if total_files == 0:
                # Early return if folder is empty
                self._finalize_scan(
                    "Folder Scan", start_time_iso, start_epoch, 
                    0, 0, 0, 0, [], finished_callback
                )
                return

            # 2. Multithreaded Scan Execution
            # Using custom thread counts configured
            max_workers = self.num_threads
            futures: List[Tuple[str, Future]] = []
            
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                for file_path in files_to_scan:
                    if self.cancel_requested:
                        break
                    # Submit task
                    future = executor.submit(self.scan_single_file, file_path)
                    futures.append((file_path, future))
                
                # Monitor futures
                for file_path, future in futures:
                    if self.cancel_requested:
                        # Cancel remaining futures
                        future.cancel()
                        continue
                    
                    try:
                        # Notify GUI which file is scanning
                        progress_callback({
                            "phase": "scanning",
                            "current_file": file_path,
                            "scanned_count": scanned_count,
                            "total_count": total_files,
                            "infected_count": infected_count,
                            "suspicious_count": suspicious_count,
                            "clean_count": clean_count,
                            "speed": round(scanned_count / max(0.1, time.time() - start_epoch), 1)
                        })
                        
                        # Wait for result
                        res = future.result()
                        scan_results.append(res)
                        
                        scanned_count += 1
                        if res["status"] == "Infected":
                            infected_count += 1
                        elif res["status"] == "Suspicious":
                            suspicious_count += 1
                        elif res["status"] == "Clean":
                            clean_count += 1
                            
                    except Exception as e:
                        scanned_count += 1
                        logger.error(f"Error scanning {file_path} in thread pool: {e}")
                        
            # 3. Finalize scan
            self._finalize_scan(
                "Folder Scan", start_time_iso, start_epoch,
                scanned_count, clean_count, suspicious_count, infected_count, 
                scan_results, finished_callback
            )

        # Run worker in separate thread to prevent UI freezing
        scan_thread = threading.Thread(target=worker_target, daemon=True)
        scan_thread.start()

    def _finalize_scan(self, scan_type: str, start_time_iso: str, start_epoch: float, 
                       total: int, clean: int, suspicious: int, infected: int, 
                       results: List[Dict[str, Any]], 
                       finished_callback: Callable[[int, Dict[str, Any], List[Dict[str, Any]]], None]) -> None:
        """Saves details to SQLite DB, writes to log, and triggers completion callback."""
        end_time_iso = datetime.datetime.now().isoformat()
        duration = round(time.time() - start_epoch, 4)
        avg_speed = round(total / max(0.1, duration), 2)
        
        # Save scan history to database
        db_id = 0
        try:
            db_id = self.db_manager.insert_scan_history(
                scan_type=scan_type,
                start_time=start_time_iso,
                end_time=end_time_iso,
                total_files=total,
                clean_files=clean,
                suspicious_files=suspicious,
                infected_files=infected,
                duration=duration,
                average_speed=avg_speed
            )
        except Exception as e:
            logger.error(f"Error saving scan history to DB: {e}")

        # Construct Summary Stats
        stats = {
            "db_id": db_id,
            "scan_type": scan_type,
            "start_time": start_time_iso,
            "end_time": end_time_iso,
            "total_files": total,
            "clean_files": clean,
            "suspicious_files": suspicious,
            "infected_files": infected,
            "duration": duration,
            "average_speed": avg_speed,
            "cancelled": self.cancel_requested
        }

        # Log details to scan.log
        status_text = "COMPLETED" if not self.cancel_requested else "CANCELLED"
        logger.info(
            f"Scan {status_text}. History ID: {db_id}. "
            f"Duration: {duration}s. Scanned: {total}. Clean: {clean}. "
            f"Suspicious: {suspicious}. Infected: {infected}."
        )
        for res in results:
            if res["status"] in ("Infected", "Suspicious"):
                logger.warning(
                    f"Threat Found - Status: {res['status']}. "
                    f"File: {res['path']}. SHA256: {res['sha256']}. "
                    f"Detail: {res['threat_details']}"
                )

        # Update state
        with self._scan_lock:
            self._is_scanning = False
            self.cancel_requested = False

        # Fire callback
        finished_callback(db_id, stats, results)

    def cancel_scan(self) -> None:
        """Sets the flag to cancel current directory scanning."""
        if self._is_scanning:
            self.cancel_requested = True
            logger.warning("Scan cancellation requested by user.")

    def is_scanning(self) -> bool:
        """Returns True if scanning is currently active."""
        return self._is_scanning
