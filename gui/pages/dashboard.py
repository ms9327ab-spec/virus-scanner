import customtkinter as ctk
import datetime
from typing import Any
from gui.components import StatusCard, ScrollableTable

class DashboardPage(ctk.CTkFrame):
    """The central dashboard view showing key metrics, shortcuts, and recent history."""
    
    def __init__(self, master: Any, app_instance: Any) -> None:
        super().__init__(master, fg_color="#0f172a")
        self.app = app_instance
        self.db = app_instance.db_manager

        self._setup_layout()
        self.refresh_stats()

    def _setup_layout(self) -> None:
        # Title Header
        title_lbl = ctk.CTkLabel(
            self, text="Dashboard", 
            font=ctk.CTkFont(family="Inter", size=24, weight="bold"),
            text_color="#f8fafc", anchor="w"
        )
        title_lbl.pack(fill="x", padx=30, pady=(25, 15))

        # 2x3 Grid for Status Cards
        cards_frame = ctk.CTkFrame(self, fg_color="transparent")
        cards_frame.pack(fill="x", padx=30, pady=10)
        
        cards_frame.grid_columnconfigure((0, 1, 2), weight=1, uniform="equal")
        cards_frame.grid_rowconfigure((0, 1), weight=1)

        self.card_total = StatusCard(cards_frame, "Total Files Scanned", "0", accent_color="#3b82f6")
        self.card_total.grid(row=0, column=0, padx=8, pady=8, sticky="nsew")

        self.card_clean = StatusCard(cards_frame, "Clean Files", "0", accent_color="#10b981")
        self.card_clean.grid(row=0, column=1, padx=8, pady=8, sticky="nsew")

        self.card_suspicious = StatusCard(cards_frame, "Suspicious Files", "0", accent_color="#f59e0b")
        self.card_suspicious.grid(row=0, column=2, padx=8, pady=8, sticky="nsew")

        self.card_infected = StatusCard(cards_frame, "Infected Files", "0", accent_color="#ef4444")
        self.card_infected.grid(row=1, column=0, padx=8, pady=8, sticky="nsew")

        self.card_last_scan = StatusCard(cards_frame, "Last Scan Time", "Never", accent_color="#a855f7")
        self.card_last_scan.grid(row=1, column=1, padx=8, pady=8, sticky="nsew")

        self.card_speed = StatusCard(cards_frame, "Avg Scan Speed", "0.0 F/s", accent_color="#06b6d4")
        self.card_speed.grid(row=1, column=2, padx=8, pady=8, sticky="nsew")

        # Shortcuts & Recent Scans split area
        content_frame = ctk.CTkFrame(self, fg_color="transparent")
        content_frame.pack(fill="both", expand=True, padx=30, pady=(15, 25))
        content_frame.grid_columnconfigure(0, weight=1, minsize=180)
        content_frame.grid_columnconfigure(1, weight=3)
        content_frame.grid_rowconfigure(0, weight=1)

        # Left Column - Quick Actions
        actions_frame = ctk.CTkFrame(content_frame, fg_color="#1e293b", border_color="#334155", border_width=1, corner_radius=12)
        actions_frame.grid(row=0, column=0, padx=(0, 10), pady=0, sticky="nsew")
        
        act_title = ctk.CTkLabel(
            actions_frame, text="Quick Actions",
            font=ctk.CTkFont(family="Inter", size=14, weight="bold"),
            text_color="#f8fafc"
        )
        act_title.pack(anchor="w", padx=15, pady=(15, 10))

        btn_quick = ctk.CTkButton(
            actions_frame, text="Scan Single File", fg_color="#3b82f6", hover_color="#2563eb",
            font=ctk.CTkFont(family="Inter", size=12, weight="bold"), height=36,
            command=lambda: self.app.show_page("quick_scan")
        )
        btn_quick.pack(fill="x", padx=15, pady=8)

        btn_folder = ctk.CTkButton(
            actions_frame, text="Scan Entire Folder", fg_color="#10b981", hover_color="#059669",
            font=ctk.CTkFont(family="Inter", size=12, weight="bold"), height=36,
            command=lambda: self.app.show_page("folder_scan")
        )
        btn_folder.pack(fill="x", padx=15, pady=8)

        # Right Column - Recent History
        history_section = ctk.CTkFrame(content_frame, fg_color="transparent")
        history_section.grid(row=0, column=1, padx=(10, 0), pady=0, sticky="nsew")
        
        hist_title = ctk.CTkLabel(
            history_section, text="Recent Scan Activity",
            font=ctk.CTkFont(family="Inter", size=14, weight="bold"),
            text_color="#f8fafc", anchor="w"
        )
        hist_title.pack(fill="x", pady=(0, 8))

        # Recent scans table
        headers = ["Type", "Date/Time", "Scanned", "Threats (I / S)", "Duration"]
        self.table = ScrollableTable(history_section, headers=headers, column_widths=[100, 160, 80, 120, 80], height=180)
        self.table.pack(fill="both", expand=True)

    def refresh_stats(self) -> None:
        """Retrieves statistics from SQLite and updates the screen elements."""
        stats = self.db.get_aggregate_stats()
        
        self.card_total.update_value(f"{stats['total_files']:,}")
        self.card_clean.update_value(f"{stats['clean_files']:,}")
        self.card_suspicious.update_value(f"{stats['suspicious_files']:,}")
        self.card_infected.update_value(f"{stats['infected_files']:,}")
        
        # Format last scan time
        last_time = stats["last_scan_time"]
        if last_time and last_time != "Never":
            try:
                dt = datetime.datetime.fromisoformat(last_time)
                last_time = dt.strftime("%Y-%m-%d %H:%M")
            except Exception:
                pass
        self.card_last_scan.update_value(last_time or "Never")
        
        self.card_speed.update_value(f"{stats['avg_scan_speed']} F/s")

        # Refresh recent scans table
        self.table.clear()
        recent_scans = self.db.get_scan_history(limit=5)
        
        for scan in recent_scans:
            # Parse start time
            time_display = scan["start_time"]
            try:
                dt = datetime.datetime.fromisoformat(scan["start_time"])
                time_display = dt.strftime("%Y-%m-%d %H:%M:%S")
            except Exception:
                pass
                
            threats_str = f"{scan['infected_files']} / {scan['suspicious_files']}"
            duration_str = f"{scan['duration']:.2f}s"
            
            # Highlight if threats found
            if scan['infected_files'] > 0 or scan['suspicious_files'] > 0:
                threat_tag = ctk.CTkFrame(self, fg_color="#2d1a1d", border_color="#ef4444", border_width=1, corner_radius=20)
                threat_lbl = ctk.CTkLabel(threat_tag, text=threats_str, font=ctk.CTkFont(family="Inter", size=11, weight="bold"), text_color="#ef4444")
                threat_lbl.pack(padx=8, pady=2)
            else:
                threat_tag = ctk.CTkFrame(self, fg_color="#142e24", border_color="#10b981", border_width=1, corner_radius=20)
                threat_lbl = ctk.CTkLabel(threat_tag, text="0 / 0", font=ctk.CTkFont(family="Inter", size=11, weight="bold"), text_color="#10b981")
                threat_lbl.pack(padx=8, pady=2)

            self.table.add_row([
                scan["scan_type"],
                time_display,
                scan["total_files"],
                threat_tag,
                duration_str
            ])
