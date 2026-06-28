import os
import shutil
import datetime
from typing import Optional, Dict, Any, List
from database.db_manager import DatabaseManager

class QuarantineManager:
    """Manages file quarantine copying, naming, and SQLite registration."""

    def __init__(self, quarantine_dir: str, db_manager: DatabaseManager) -> None:
        self.quarantine_dir = os.path.abspath(quarantine_dir)
        self.db_manager = db_manager
        self._ensure_quarantine_dir()

    def _ensure_quarantine_dir(self) -> None:
        """Ensures the quarantine directory exists."""
        if not os.path.exists(self.quarantine_dir):
            os.makedirs(self.quarantine_dir, exist_ok=True)

    def quarantine_file(self, file_path: str, sha256: str, detected_as: str) -> bool:
        """Copies a suspicious file to the quarantine directory with .quarantine extension.
        
        Original file is NEVER deleted.
        """
        if not os.path.exists(file_path):
            return False

        try:
            original_name = os.path.basename(file_path)
            original_path = os.path.abspath(file_path)
            file_size = os.path.getsize(file_path)
            
            # Form unique quarantine name to prevent collisions
            quarantine_name = f"{original_name}.quarantine"
            quarantine_path = os.path.join(self.quarantine_dir, quarantine_name)
            
            counter = 1
            while os.path.exists(quarantine_path):
                quarantine_name = f"{original_name}_{counter}.quarantine"
                quarantine_path = os.path.join(self.quarantine_dir, quarantine_name)
                counter += 1

            # Copy file to quarantine
            shutil.copy2(original_path, quarantine_path)
            
            # Register in SQLite database
            now_str = datetime.datetime.now().isoformat()
            self.db_manager.insert_quarantine(
                original_name=original_name,
                original_path=original_path,
                quarantine_name=quarantine_name,
                quarantine_path=quarantine_path,
                file_size=file_size,
                sha256=sha256,
                detected_as=detected_as,
                quarantined_at=now_str
            )
            return True
        except Exception as e:
            print(f"Error during quarantine: {e}")
            return False

    def restore_file(self, item_id: int) -> bool:
        """Restores a quarantined file back to its original path, then removes it from quarantine."""
        try:
            item = self.db_manager.remove_quarantine_item(item_id)
            if not item:
                return False

            quar_path = item["quarantine_path"]
            orig_path = item["original_path"]

            # If the quarantined file still exists, move it back
            if os.path.exists(quar_path):
                # Ensure the original directory exists in case it was deleted
                orig_dir = os.path.dirname(orig_path)
                if orig_dir and not os.path.exists(orig_dir):
                    os.makedirs(orig_dir, exist_ok=True)
                
                # Check if file already exists at original path; if so, backup or overwrite
                # Since we don't want to fail, we will overwrite or create a copy
                shutil.copy2(quar_path, orig_path)
                os.remove(quar_path)
                return True
            return False
        except Exception as e:
            print(f"Error during restore: {e}")
            return False

    def delete_permanently(self, item_id: int) -> bool:
        """Deletes a file permanently from quarantine (does not touch original file)."""
        try:
            item = self.db_manager.remove_quarantine_item(item_id)
            if not item:
                return False

            quar_path = item["quarantine_path"]
            if os.path.exists(quar_path):
                os.remove(quar_path)
                return True
            return True
        except Exception as e:
            print(f"Error deleting quarantine item: {e}")
            return False

    def get_quarantined_items(self) -> List[Dict[str, Any]]:
        """Retrieves list of items currently quarantined."""
        return self.db_manager.get_quarantine_items()
