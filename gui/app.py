import customtkinter as ctk
import os
from typing import Dict, Any, Type

from config import AppConfig
from database.db_manager import DatabaseManager
from core.quarantine import QuarantineManager
from core.scanner import Scanner
from reports.report_generator import ReportGenerator

# Import pages
from gui.pages import (
    DashboardPage, QuickScanPage, FolderScanPage, ScanHistoryPage,
    ReportsPage, QuarantinePage, SettingsPage, AboutPage
)
from gui.components import NotificationToast

class App(ctk.CTk):
    """The central application window and controller for LiteGuard."""

    def __init__(self) -> None:
        super().__init__()

        # 1. Load Configurations & Systems
        self.config = AppConfig()
        
        # Set Appearance Theme
        ctk.set_appearance_mode(self.config.theme)
        ctk.set_default_color_theme("blue")  # Standard CTA highlight

        # Init Core managers
        db_path = self.config.get_absolute_db_path()
        self.db_manager = DatabaseManager(db_path)
        self.quarantine_manager = QuarantineManager("quarantine", self.db_manager)
        self.report_generator = ReportGenerator("reports", self.db_manager)
        
        self.scanner = Scanner(
            db_manager=self.db_manager,
            quarantine_manager=self.quarantine_manager,
            num_threads=self.config.scan_threads,
            auto_quarantine=True
        )

        # 2. Window Setup
        self.title("LiteGuard - Virus File Scanner")
        self.geometry("1100x650")
        self.minsize(980, 600)
        
        # Intercept close window protocol to shut down scan worker threads safely
        self.protocol("WM_DELETE_WINDOW", self._on_closing)

        # 3. Main Grid Layout
        self.grid_columnconfigure(0, weight=0, minsize=220)  # Left Sidebar
        self.grid_columnconfigure(1, weight=1)              # Main content view
        self.grid_rowconfigure(0, weight=1)

        # Draw UI
        self._setup_sidebar()
        self._setup_main_container()

        # Load starting page
        self.active_page = ""
        self.current_page_frame: ctk.CTkFrame = None
        self.show_page("dashboard")

    def _setup_sidebar(self) -> None:
        """Draws the sidebar, application branding, and page buttons."""
        self.sidebar_frame = ctk.CTkFrame(self, fg_color="#1e293b", corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(9, weight=1) # Push version text to bottom

        # App Brand Title
        brand_lbl = ctk.CTkLabel(
            self.sidebar_frame, text="LiteGuard",
            font=ctk.CTkFont(family="Inter", size=22, weight="bold"),
            text_color="#3b82f6"
        )
        brand_lbl.grid(row=0, column=0, padx=20, pady=(25, 2))

        tagline_lbl = ctk.CTkLabel(
            self.sidebar_frame, text="EDUCATIONAL SECURITY",
            font=ctk.CTkFont(family="Inter", size=9, weight="bold"),
            text_color="#64748b"
        )
        tagline_lbl.grid(row=1, column=0, padx=20, pady=(0, 25))

        # Page buttons map
        self.sidebar_buttons: Dict[str, ctk.CTkButton] = {}
        
        menu_items = [
            ("dashboard", "Dashboard"),
            ("quick_scan", "Quick Scan"),
            ("folder_scan", "Folder Scan"),
            ("scan_history", "Scan History"),
            ("reports", "Scan Reports"),
            ("quarantine", "Quarantine"),
            ("settings", "Settings"),
            ("about", "About LiteGuard")
        ]

        for idx, (page_id, display_name) in enumerate(menu_items):
            btn = ctk.CTkButton(
                self.sidebar_frame, text=display_name,
                fg_color="transparent", text_color="#94a3b8", hover_color="#334155",
                anchor="w", font=ctk.CTkFont(family="Inter", size=13, weight="bold"),
                height=38, corner_radius=8,
                command=lambda p=page_id: self.show_page(p)
            )
            btn.grid(row=idx + 2, column=0, padx=15, pady=4, sticky="ew")
            self.sidebar_buttons[page_id] = btn

        # Footer/version
        version_lbl = ctk.CTkLabel(
            self.sidebar_frame, text="LiteGuard v1.0.0\nOffline Scanner Only",
            font=ctk.CTkFont(family="Inter", size=10), text_color="#475569", justify="center"
        )
        version_lbl.grid(row=10, column=0, pady=20, sticky="s")

    def _setup_main_container(self) -> None:
        """Sets up the container frame where pages are loaded."""
        self.main_container = ctk.CTkFrame(self, fg_color="#0f172a", corner_radius=0)
        self.main_container.grid(row=0, column=1, sticky="nsew")

    def show_page(self, page_name: str) -> None:
        """Destroys current page and swaps in requested frame module."""
        if self.active_page == page_name and self.current_page_frame:
            return # Already on page

        # If a scan is currently active, warn user if they try to browse away from the scanning screen
        if self.active_page == "folder_scan" and self.scanner.is_scanning():
            # Simply warn but allow. Or keep user on screen.
            pass

        # 1. Update button styling
        for pid, button in self.sidebar_buttons.items():
            if pid == page_name:
                button.configure(fg_color="#3b82f6", text_color="#ffffff", hover_color="#2563eb")
            else:
                button.configure(fg_color="transparent", text_color="#94a3b8", hover_color="#334155")

        # 2. Destroy old frame
        if self.current_page_frame:
            self.current_page_frame.destroy()

        # 3. Import and create page
        self.active_page = page_name
        
        pages_map: Dict[str, Type[ctk.CTkFrame]] = {
            "dashboard": DashboardPage,
            "quick_scan": QuickScanPage,
            "folder_scan": FolderScanPage,
            "scan_history": ScanHistoryPage,
            "reports": ReportsPage,
            "quarantine": QuarantinePage,
            "settings": SettingsPage,
            "about": AboutPage
        }

        page_class = pages_map.get(page_name, DashboardPage)
        self.current_page_frame = page_class(self.main_container, self)
        self.current_page_frame.pack(fill="both", expand=True)

    def show_notification(self, message: str, type: str = "success") -> None:
        """Helper to summon a sleek warning or confirmation toast pop-up."""
        toast = NotificationToast(self, message, type)
        toast.show(3000)

    def reload_database(self, new_db_path: str) -> None:
        """Switches the database connection to a new location."""
        self.db_manager = DatabaseManager(new_db_path)
        # Update components references
        self.quarantine_manager.db_manager = self.db_manager
        self.report_generator.db_manager = self.db_manager
        self.scanner.db_manager = self.db_manager
        
        # Log update
        print(f"Database reconnected at: {new_db_path}")

    def _on_closing(self) -> None:
        """Intercepts window close events to clean up threads and shut down scans."""
        if self.scanner.is_scanning():
            self.scanner.cancel_scan()
            
            # Simple wait loop for scanning threads to release lock
            # Limit wait to 1 sec to prevent GUI lockup during close
            wait_limit = 10
            while self.scanner.is_scanning() and wait_limit > 0:
                self.update()
                self.after(100)
                wait_limit -= 1
                
        self.destroy()

