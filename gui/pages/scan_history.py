import customtkinter as ctk
import datetime
from typing import Any
from gui.components import ScrollableTable

class ScanHistoryPage(ctk.CTkFrame):
    """Retrieves and displays lists of previous scan activities from SQLite db."""

    def __init__(self, master: Any, app_instance: Any) -> None:
        super().__init__(master, fg_color="#0f172a")
        self.app = app_instance
        self.db = app_instance.db_manager
        
        self._setup_layout()
        self.refresh_history()

    def _setup_layout(self) -> None:
        # Header Row
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.pack(fill="x", padx=30, pady=(25, 10))
        
        title_lbl = ctk.CTkLabel(
            header_frame, text="Scan History", 
            font=ctk.CTkFont(family="Inter", size=24, weight="bold"),
            text_color="#f8fafc", anchor="w"
        )
        title_lbl.pack(side="left")

        # Refresh button
        btn_refresh = ctk.CTkButton(
            header_frame, text="Refresh Logs", fg_color="#3b82f6", hover_color="#2563eb",
            font=ctk.CTkFont(family="Inter", size=12, weight="bold"), height=30, width=100,
            command=self.refresh_history
        )
        btn_refresh.pack(side="right")

        # Container
        self.container = ctk.CTkFrame(self, fg_color="#1e293b", border_color="#334155", border_width=1, corner_radius=12)
        self.container.pack(fill="both", expand=True, padx=30, pady=(0, 30))

        # Table setup
        headers = ["ID", "Scan Type", "Date/Time", "Duration", "Files", "Clean", "Suspicious", "Infected", "Speed"]
        self.table = ScrollableTable(
            self.container, 
            headers=headers, 
            column_widths=[40, 90, 140, 70, 50, 50, 80, 70, 70],
            height=400
        )
        self.table.pack(fill="both", expand=True, padx=15, pady=15)

    def refresh_history(self) -> None:
        """Reloads scans lists from SQLite."""
        self.table.clear()
        
        try:
            history = self.db.get_scan_history(limit=100)
            
            for item in history:
                # Format timestamps
                dt_str = item["start_time"]
                try:
                    dt = datetime.datetime.fromisoformat(item["start_time"])
                    dt_str = dt.strftime("%Y-%m-%d %H:%M:%S")
                except Exception:
                    pass
                
                # Setup colors for suspicious/infected counts
                susp_val = item["suspicious_files"]
                inf_val = item["infected_files"]
                
                susp_badge = self._make_numeric_badge(susp_val, "#f59e0b" if susp_val > 0 else "#94a3b8")
                inf_badge = self._make_numeric_badge(inf_val, "#ef4444" if inf_val > 0 else "#94a3b8")
                
                self.table.add_row([
                    f"#{item['id']}",
                    item["scan_type"],
                    dt_str,
                    f"{item['duration']:.2f}s",
                    str(item["total_files"]),
                    str(item["clean_files"]),
                    susp_badge,
                    inf_badge,
                    f"{item['average_speed']:.1f} F/s"
                ])
                
            if not history:
                lbl_empty = ctk.CTkLabel(
                    self.table, text="No scans recorded in the database.", 
                    font=ctk.CTkFont(family="Inter", size=13), text_color="#64748b"
                )
                lbl_empty.pack(pady=40)
        except Exception as e:
            print(f"Error loading scan history list: {e}")

    def _make_numeric_badge(self, val: int, text_color: str) -> ctk.CTkFrame:
        """Utility to color code counts higher than zero."""
        badge = ctk.CTkFrame(self.table, fg_color="transparent")
        lbl = ctk.CTkLabel(
            badge, text=str(val), 
            font=ctk.CTkFont(family="Inter", size=12, weight="bold" if val > 0 else "normal"),
            text_color=text_color, anchor="center"
        )
        lbl.pack()
        return badge
