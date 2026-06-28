import customtkinter as ctk
import os
import webbrowser
from typing import Any
from gui.components import ScrollableTable

class ReportsPage(ctk.CTkFrame):
    """Lists generated scan reports (HTML/CSV) and allows users to open or delete them."""

    def __init__(self, master: Any, app_instance: Any) -> None:
        super().__init__(master, fg_color="#0f172a")
        self.app = app_instance
        self.db = app_instance.db_manager
        
        self._setup_layout()
        self.refresh_reports()

    def _setup_layout(self) -> None:
        # Header Row
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.pack(fill="x", padx=30, pady=(25, 10))
        
        title_lbl = ctk.CTkLabel(
            header_frame, text="Scan Reports", 
            font=ctk.CTkFont(family="Inter", size=24, weight="bold"),
            text_color="#f8fafc", anchor="w"
        )
        title_lbl.pack(side="left")

        # Refresh button
        btn_refresh = ctk.CTkButton(
            header_frame, text="Refresh", fg_color="#3b82f6", hover_color="#2563eb",
            font=ctk.CTkFont(family="Inter", size=12, weight="bold"), height=30, width=80,
            command=self.refresh_reports
        )
        btn_refresh.pack(side="right")

        # Container
        self.container = ctk.CTkFrame(self, fg_color="#1e293b", border_color="#334155", border_width=1, corner_radius=12)
        self.container.pack(fill="both", expand=True, padx=30, pady=(0, 30))

        # Table setup
        headers = ["ID", "Date/Time", "Format", "Files Checked", "Summary Results", "Actions"]
        self.table = ScrollableTable(
            self.container, 
            headers=headers, 
            column_widths=[40, 140, 70, 90, 200, 140],
            height=400
        )
        self.table.pack(fill="both", expand=True, padx=15, pady=15)

    def refresh_reports(self) -> None:
        """Reloads reports items from database."""
        self.table.clear()
        
        try:
            reports = self.db.get_reports(limit=100)
            
            for rep in reports:
                # Row action buttons container
                action_frame = ctk.CTkFrame(self.table, fg_color="transparent")
                
                # Capture variable bindings
                rep_id = rep["id"]
                file_path = rep["file_path"]
                
                btn_open = ctk.CTkButton(
                    action_frame, text="Open", fg_color="#3b82f6", hover_color="#2563eb",
                    font=ctk.CTkFont(family="Inter", size=10, weight="bold"), height=24, width=55,
                    command=lambda p=file_path: self._open_report_file(p)
                )
                btn_open.pack(side="left", padx=2)

                btn_del = ctk.CTkButton(
                    action_frame, text="Delete", fg_color="#ef4444", hover_color="#dc2626",
                    font=ctk.CTkFont(family="Inter", size=10, weight="bold"), height=24, width=55,
                    command=lambda i=rep_id, p=file_path: self._delete_report(i, p)
                )
                btn_del.pack(side="left", padx=2)

                # Format badge
                fmt = rep["report_type"]
                fmt_badge = ctk.CTkFrame(self.table, corner_radius=15, border_width=1)
                if fmt == "HTML":
                    fmt_badge.configure(fg_color="#1a2342", border_color="#3b82f6")
                    color = "#3b82f6"
                else:
                    fmt_badge.configure(fg_color="#142e24", border_color="#10b981")
                    color = "#10b981"
                    
                fmt_lbl = ctk.CTkLabel(
                    fmt_badge, text=fmt, font=ctk.CTkFont(family="Inter", size=9, weight="bold"), text_color=color
                )
                fmt_lbl.pack(padx=8, pady=2)

                self.table.add_row([
                    f"#{rep_id}",
                    rep["date_time"],
                    fmt_badge,
                    str(rep["total_files"]),
                    rep["result_summary"],
                    action_frame
                ])
                
            if not reports:
                lbl_empty = ctk.CTkLabel(
                    self.table, text="No reports generated yet.", 
                    font=ctk.CTkFont(family="Inter", size=13), text_color="#64748b"
                )
                lbl_empty.pack(pady=40)
        except Exception as e:
            print(f"Error loading reports database: {e}")

    def _open_report_file(self, file_path: str) -> None:
        """Opens the report using the operating system's default viewer."""
        if os.path.exists(file_path):
            try:
                # webbrowser.open handles absolute local files cleanly across OS
                webbrowser.open(f"file:///{os.path.abspath(file_path)}")
                self.app.show_notification("Report opened in browser.", type="success")
            except Exception as e:
                self.app.show_notification(f"Failed to open report: {e}", type="error")
        else:
            self.app.show_notification("Report file no longer exists on disk.", type="error")

    def _delete_report(self, report_id: int, file_path: str) -> None:
        """Removes the report file from disk and deletes database log."""
        try:
            # Delete file on disk if it exists
            if os.path.exists(file_path):
                os.remove(file_path)
            
            # Delete from DB
            ok = self.db.delete_report(report_id)
            if ok:
                self.app.show_notification("Report deleted successfully.", type="success")
                self.refresh_reports()
            else:
                self.app.show_notification("Failed to delete report from database.", type="error")
        except Exception as e:
            self.app.show_notification(f"Error deleting report: {e}", type="error")

