import customtkinter as ctk
import os
from tkinter import filedialog
from typing import Any

class SettingsPage(ctk.CTkFrame):
    """Provides form controls to modify and save app settings dynamically."""

    def __init__(self, master: Any, app_instance: Any) -> None:
        super().__init__(master, fg_color="#0f172a")
        self.app = app_instance
        self.config = app_instance.config
        
        self._setup_layout()

    def _setup_layout(self) -> None:
        # Title
        title_lbl = ctk.CTkLabel(
            self, text="Settings", 
            font=ctk.CTkFont(family="Inter", size=24, weight="bold"),
            text_color="#f8fafc", anchor="w"
        )
        title_lbl.pack(fill="x", padx=30, pady=(25, 20))

        # Settings Container
        container = ctk.CTkFrame(self, fg_color="#1e293b", border_color="#334155", border_width=1, corner_radius=12)
        container.pack(fill="both", expand=True, padx=30, pady=(0, 30))

        scroll_container = ctk.CTkScrollableFrame(container, fg_color="transparent")
        scroll_container.pack(fill="both", expand=True, padx=15, pady=15)

        # 1. Appearance Theme
        self._create_setting_header(scroll_container, "Aesthetics & Appearance")
        
        theme_frame = ctk.CTkFrame(scroll_container, fg_color="transparent")
        theme_frame.pack(fill="x", pady=10)
        
        theme_lbl = ctk.CTkLabel(
            theme_frame, text="Application Theme", 
            font=ctk.CTkFont(family="Inter", size=13, weight="bold"), text_color="#f8fafc"
        )
        theme_lbl.pack(side="left", padx=10)
        
        self.theme_menu = ctk.CTkOptionMenu(
            theme_frame, values=["Dark", "Light", "System"],
            fg_color="#3b82f6", button_color="#2563eb", button_hover_color="#1d4ed8",
            dropdown_fg_color="#1e293b", dropdown_hover_color="#334155",
            command=self._on_theme_changed
        )
        self.theme_menu.set(self.config.theme)
        self.theme_menu.pack(side="right", padx=10)

        # Divider
        self._create_divider(scroll_container)

        # 2. Scanning Threads
        self._create_setting_header(scroll_container, "Performance & Multi-threading")

        thread_frame = ctk.CTkFrame(scroll_container, fg_color="transparent")
        thread_frame.pack(fill="x", pady=10)
        
        thread_lbl_box = ctk.CTkFrame(thread_frame, fg_color="transparent")
        thread_lbl_box.pack(side="left", padx=10)
        
        thread_lbl = ctk.CTkLabel(
            thread_lbl_box, text="Scanning Thread Count", 
            font=ctk.CTkFont(family="Inter", size=13, weight="bold"), text_color="#f8fafc"
        )
        thread_lbl.pack(anchor="w")
        
        self.thread_val_lbl = ctk.CTkLabel(
            thread_lbl_box, text=f"Currently active: {self.config.scan_threads} threads",
            font=ctk.CTkFont(family="Inter", size=11), text_color="#94a3b8"
        )
        self.thread_val_lbl.pack(anchor="w")

        self.thread_slider = ctk.CTkSlider(
            thread_frame, from_=1, to=16, number_of_steps=15,
            button_color="#10b981", button_hover_color="#059669",
            progress_color="#10b981", fg_color="#334155",
            command=self._on_threads_changed
        )
        self.thread_slider.set(self.config.scan_threads)
        self.thread_slider.pack(side="right", padx=10, fill="x", expand=True)

        # Divider
        self._create_divider(scroll_container)

        # 3. Reports Preferences
        self._create_setting_header(scroll_container, "Reports & Auto-save")

        reports_frame = ctk.CTkFrame(scroll_container, fg_color="transparent")
        reports_frame.pack(fill="x", pady=10)
        
        self.chk_autosave = ctk.CTkCheckBox(
            reports_frame, text="Auto-Save Reports (HTML & CSV)",
            font=ctk.CTkFont(family="Inter", size=13, weight="bold"), text_color="#f8fafc",
            checkmark_color="#ffffff", fg_color="#3b82f6", hover_color="#2563eb",
            command=self._on_autosave_changed
        )
        self.chk_autosave.pack(side="left", padx=10)
        if self.config.auto_save_reports:
            self.chk_autosave.select()
        else:
            self.chk_autosave.deselect()

        # Divider
        self._create_divider(scroll_container)

        # 4. Database Location
        self._create_setting_header(scroll_container, "Storage & Data Paths")

        db_frame = ctk.CTkFrame(scroll_container, fg_color="transparent")
        db_frame.pack(fill="x", pady=10)
        
        db_lbl = ctk.CTkLabel(
            db_frame, text="SQLite Database Path", 
            font=ctk.CTkFont(family="Inter", size=13, weight="bold"), text_color="#f8fafc"
        )
        db_lbl.pack(anchor="w", padx=10, pady=(0, 5))

        db_control = ctk.CTkFrame(db_frame, fg_color="transparent")
        db_control.pack(fill="x", padx=10)

        self.db_entry = ctk.CTkEntry(
            db_control, fg_color="#1e293b", border_color="#334155", border_width=1,
            text_color="#f8fafc", height=32
        )
        self.db_entry.insert(0, self.config.database_path)
        self.db_entry.configure(state="disabled") # readonly to prevent typos, require browser
        self.db_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))

        btn_browse = ctk.CTkButton(
            db_control, text="Browse...", fg_color="#3b82f6", hover_color="#2563eb",
            font=ctk.CTkFont(family="Inter", size=11, weight="bold"), height=32, width=80,
            command=self._browse_db_path
        )
        btn_browse.pack(side="right")

    def _create_setting_header(self, parent: Any, text: str) -> None:
        lbl = ctk.CTkLabel(
            parent, text=text, 
            font=ctk.CTkFont(family="Inter", size=14, weight="bold"),
            text_color="#94a3b8", anchor="w"
        )
        lbl.pack(fill="x", pady=(10, 5), padx=10)

    def _create_divider(self, parent: Any) -> None:
        div = ctk.CTkFrame(parent, height=1, fg_color="#334155")
        div.pack(fill="x", pady=15)

    def _on_theme_changed(self, choice: str) -> None:
        """Invoked when the user selects a new dropdown appearance mode."""
        self.config.theme = choice
        ctk.set_appearance_mode(choice)
        self.app.show_notification(f"Theme updated to {choice}", type="info")

    def _on_threads_changed(self, value: float) -> None:
        """Invoked when user releases or moves active threads count slider."""
        threads = int(value)
        self.config.scan_threads = threads
        self.thread_val_lbl.configure(text=f"Currently active: {threads} threads")
        self.app.scanner.num_threads = threads

    def _on_autosave_changed(self) -> None:
        """Checkbox toggling."""
        is_checked = self.chk_autosave.get() == 1
        self.config.auto_save_reports = is_checked
        self.app.show_notification("Reporting preferences updated.", type="info")

    def _browse_db_path(self) -> None:
        """Triggers filedialog save window for DB redirection."""
        initial_file = os.path.basename(self.config.database_path)
        path = filedialog.asksaveasfilename(
            title="Select SQLite Database File",
            filetypes=[("SQLite DB Files", "*.db"), ("All Files", "*.*")],
            defaultextension=".db",
            initialfile=initial_file
        )
        if path:
            self.config.database_path = path
            
            # Reconfigure entry
            self.db_entry.configure(state="normal")
            self.db_entry.delete(0, "end")
            self.db_entry.insert(0, path)
            self.db_entry.configure(state="disabled")
            
            # Re-instantiate database manager in main app
            self.app.reload_database(path)
            self.app.show_notification("Database path updated and reconnected.", type="success")

