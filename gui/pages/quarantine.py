import customtkinter as ctk
import datetime
from typing import Any
from gui.components import ScrollableTable

class QuarantinePage(ctk.CTkFrame):
    """Visual panel displaying and managing quarantined files, offering restore or delete actions."""

    def __init__(self, master: Any, app_instance: Any) -> None:
        super().__init__(master, fg_color="#0f172a")
        self.app = app_instance
        self.quar_manager = app_instance.quarantine_manager
        
        self._setup_layout()
        self.refresh_quarantine()

    def _setup_layout(self) -> None:
        # Header Row
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.pack(fill="x", padx=30, pady=(25, 10))
        
        title_lbl = ctk.CTkLabel(
            header_frame, text="Quarantined Files", 
            font=ctk.CTkFont(family="Inter", size=24, weight="bold"),
            text_color="#f8fafc", anchor="w"
        )
        title_lbl.pack(side="left")

        # Refresh button
        btn_refresh = ctk.CTkButton(
            header_frame, text="Refresh", fg_color="#3b82f6", hover_color="#2563eb",
            font=ctk.CTkFont(family="Inter", size=12, weight="bold"), height=30, width=80,
            command=self.refresh_quarantine
        )
        btn_refresh.pack(side="right")

        # Subtitle summary alert
        self.info_lbl = ctk.CTkLabel(
            self, text="Files identified as suspicious or infected are isolated here with added safety extensions (.quarantine). Original files are left intact.",
            font=ctk.CTkFont(family="Inter", size=12), text_color="#94a3b8", anchor="w"
        )
        self.info_lbl.pack(fill="x", padx=30, pady=(0, 15))

        # Container
        self.container = ctk.CTkFrame(self, fg_color="#1e293b", border_color="#334155", border_width=1, corner_radius=12)
        self.container.pack(fill="both", expand=True, padx=30, pady=(0, 30))

        # Table setup
        headers = ["File Name", "Original Path", "Size", "Detected As", "Quarantined At", "Actions"]
        self.table = ScrollableTable(
            self.container, 
            headers=headers, 
            column_widths=[140, 180, 80, 100, 140, 130],
            height=400
        )
        self.table.pack(fill="both", expand=True, padx=15, pady=15)

    def refresh_quarantine(self) -> None:
        """Queries quarantine items from DB and updates the table rows."""
        self.table.clear()
        
        try:
            items = self.quar_manager.get_quarantined_items()
            
            for item in items:
                item_id = item["id"]
                orig_name = item["original_name"]
                orig_path = item["original_path"]
                size_formatted = f"{item['file_size']/1024:.2f} KB" if item['file_size'] > 1024 else f"{item['file_size']} B"
                
                # Format timestamp
                q_time = item["quarantined_at"]
                try:
                    dt = datetime.datetime.fromisoformat(q_time)
                    q_time = dt.strftime("%Y-%m-%d %H:%M")
                except Exception:
                    pass

                # Action buttons
                action_frame = ctk.CTkFrame(self.table, fg_color="transparent")
                
                btn_restore = ctk.CTkButton(
                    action_frame, text="Restore", fg_color="#10b981", hover_color="#059669",
                    font=ctk.CTkFont(family="Inter", size=10, weight="bold"), height=24, width=58,
                    command=lambda i=item_id: self._restore_file(i)
                )
                btn_restore.pack(side="left", padx=2)

                btn_delete = ctk.CTkButton(
                    action_frame, text="Remove", fg_color="#ef4444", hover_color="#dc2626",
                    font=ctk.CTkFont(family="Inter", size=10, weight="bold"), height=24, width=58,
                    command=lambda i=item_id: self._delete_permanently(i)
                )
                btn_delete.pack(side="left", padx=2)

                # Threat tag
                threat_badge = self.table.create_status_badge(item["detected_as"])

                self.table.add_row([
                    orig_name,
                    orig_path,
                    size_formatted,
                    threat_badge,
                    q_time,
                    action_frame
                ])
                
            if not items:
                lbl_empty = ctk.CTkLabel(
                    self.table, text="No items currently in quarantine.", 
                    font=ctk.CTkFont(family="Inter", size=13), text_color="#64748b"
                )
                lbl_empty.pack(pady=40)
        except Exception as e:
            print(f"Error loading quarantine files: {e}")

    def _restore_file(self, item_id: int) -> None:
        """Triggers recovery of file to its original location."""
        ok = self.quar_manager.restore_file(item_id)
        if ok:
            self.app.show_notification("File successfully restored from quarantine.", type="success")
            self.refresh_quarantine()
        else:
            self.app.show_notification("Failed to restore file. Check logs.", type="error")

    def _delete_permanently(self, item_id: int) -> None:
        """Permanently deletes the quarantine copy from the quarantine folder."""
        ok = self.quar_manager.delete_permanently(item_id)
        if ok:
            self.app.show_notification("Item deleted permanently from quarantine.", type="success")
            self.refresh_quarantine()
        else:
            self.app.show_notification("Failed to delete quarantined item.", type="error")
