import customtkinter as ctk
from typing import Any

class AboutPage(ctk.CTkFrame):
    """Simple educational page displaying licensing, developer notes, and version info."""

    def __init__(self, master: Any, app_instance: Any) -> None:
        super().__init__(master, fg_color="#0f172a")
        self.app = app_instance
        
        self._setup_layout()

    def _setup_layout(self) -> None:
        # Title Header
        title_lbl = ctk.CTkLabel(
            self, text="About LiteGuard", 
            font=ctk.CTkFont(family="Inter", size=24, weight="bold"),
            text_color="#f8fafc", anchor="w"
        )
        title_lbl.pack(fill="x", padx=30, pady=(25, 20))

        # Main containing box
        container = ctk.CTkFrame(self, fg_color="#1e293b", border_color="#334155", border_width=1, corner_radius=12)
        container.pack(fill="both", expand=True, padx=30, pady=(0, 30))

        scroll = ctk.CTkScrollableFrame(container, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=15, pady=15)

        # App Brand Header
        brand_lbl = ctk.CTkLabel(
            scroll, text="LiteGuard — Virus File Scanner",
            font=ctk.CTkFont(family="Inter", size=18, weight="bold"), text_color="#3b82f6", anchor="w"
        )
        brand_lbl.pack(fill="x", pady=(10, 5))

        version_lbl = ctk.CTkLabel(
            scroll, text="Version 1.0.0 (Educational Build)",
            font=ctk.CTkFont(family="Inter", size=12, weight="bold"), text_color="#10b981", anchor="w"
        )
        version_lbl.pack(fill="x", pady=(0, 15))

        # Purpose Description
        desc_text = (
            "LiteGuard is an offline, multi-threaded educational desktop antivirus file scanner. "
            "It is designed specifically for demonstrating security principles such as hash signature analysis, "
            "Shannon entropy calculations, and heuristic string matching algorithms.\n\n"
            "This application does not implement active kernel monitors, real-time protection shields, "
            "or malware creation files. Original scanned files are left untouched. When dangerous or "
            "suspicious files are discovered, copies are safely isolated inside a local Quarantine directory."
        )
        
        desc_lbl = ctk.CTkLabel(
            scroll, text=desc_text, font=ctk.CTkFont(family="Inter", size=13),
            text_color="#cbd5e1", justify="left", anchor="w", wraplength=600
        )
        desc_lbl.pack(fill="x", pady=5)

        self._create_divider(scroll)

        # Developer info list
        self._create_section_title(scroll, "Project Metadata")

        fields = [
            ("Developer", "Senior Full-Stack Software Engineer"),
            ("Coursework", "Computer Security / Advanced Software Design Project"),
            ("Tech Stack", "Python 3.12, CustomTkinter, SQLite, PyInstaller"),
            ("License", "MIT License (Educational Permissive)"),
            ("Github", "https://github.com/google-deepmind/antigravity")
        ]
        
        grid_frame = ctk.CTkFrame(scroll, fg_color="transparent")
        grid_frame.pack(fill="x", pady=5)
        grid_frame.grid_columnconfigure(0, weight=1, minsize=100)
        grid_frame.grid_columnconfigure(1, weight=5)

        for idx, (label, val) in enumerate(fields):
            lbl_key = ctk.CTkLabel(
                grid_frame, text=label, font=ctk.CTkFont(family="Inter", size=12, weight="bold"),
                text_color="#94a3b8", anchor="w"
            )
            lbl_key.grid(row=idx, column=0, padx=10, pady=5, sticky="w")

            lbl_val = ctk.CTkLabel(
                grid_frame, text=val, font=ctk.CTkFont(family="Inter", size=12),
                text_color="#f8fafc", anchor="w"
            )
            lbl_val.grid(row=idx, column=1, padx=10, pady=5, sticky="w")

        self._create_divider(scroll)

        # Disclaimer Box
        disclaimer_box = ctk.CTkFrame(
            scroll, fg_color="#1f1c14", border_color="#f59e0b",
            border_width=1, corner_radius=8
        )
        disclaimer_box.pack(fill="x", pady=10, ipady=8)

        disc_title = ctk.CTkLabel(
            disclaimer_box, text="EDUCATIONAL USE ONLY DISCLAIMER",
            font=ctk.CTkFont(family="Inter", size=12, weight="bold"), text_color="#f59e0b", anchor="w"
        )
        disc_title.pack(anchor="w", padx=15, pady=(5, 2))

        disc_body = (
            "LiteGuard is provided solely for educational and training purposes. It is not intended "
            "for production systems and does not provide comprehensive protection against live malware. "
            "The heuristic models are simple and are prone to false positives/negatives. Use responsibly."
        )
        disc_lbl = ctk.CTkLabel(
            disclaimer_box, text=disc_body, font=ctk.CTkFont(family="Inter", size=11),
            text_color="#f8fafc", justify="left", anchor="w", wraplength=580
        )
        disc_lbl.pack(anchor="w", padx=15, pady=(2, 5))

    def _create_section_title(self, parent: Any, text: str) -> None:
        lbl = ctk.CTkLabel(
            parent, text=text, font=ctk.CTkFont(family="Inter", size=13, weight="bold"),
            text_color="#94a3b8", anchor="w"
        )
        lbl.pack(fill="x", pady=(5, 5))

    def _create_divider(self, parent: Any) -> None:
        div = ctk.CTkFrame(parent, height=1, fg_color="#334155")
        div.pack(fill="x", pady=15)

