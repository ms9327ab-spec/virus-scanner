import customtkinter as ctk
import os
import time
import datetime
import threading
from tkinter import filedialog
from typing import Any, Dict

class QuickScanPage(ctk.CTkFrame):
    """Provides file browser triggers to scan a single file and displays its metadata and scan status."""

    def __init__(self, master: Any, app_instance: Any) -> None:
        super().__init__(master, fg_color="#0f172a")
        self.app = app_instance
        self.scanner = app_instance.scanner
        self.db = app_instance.db_manager
        
        self._setup_layout()

    def _setup_layout(self) -> None:
        # Title
        title_lbl = ctk.CTkLabel(
            self, text="Quick File Scan", 
            font=ctk.CTkFont(family="Inter", size=24, weight="bold"),
            text_color="#f8fafc", anchor="w"
        )
        title_lbl.pack(fill="x", padx=30, pady=(25, 10))
        
        subtitle_lbl = ctk.CTkLabel(
            self, text="Select a single file from your computer to analyze its signature and heuristics.",
            font=ctk.CTkFont(family="Inter", size=12),
            text_color="#94a3b8", anchor="w"
        )
        subtitle_lbl.pack(fill="x", padx=30, pady=(0, 20))

        # Main box containing select actions and results
        self.container = ctk.CTkFrame(self, fg_color="#1e293b", border_color="#334155", border_width=1, corner_radius=12)
        self.container.pack(fill="both", expand=True, padx=30, pady=(0, 30))

        # 1. Action Area (when no file is scanned yet)
        self.action_frame = ctk.CTkFrame(self.container, fg_color="transparent")
        self.action_frame.place(relx=0.5, rely=0.5, anchor="center")

        self.btn_select = ctk.CTkButton(
            self.action_frame, text="Select File to Scan", fg_color="#3b82f6", hover_color="#2563eb",
            font=ctk.CTkFont(family="Inter", size=14, weight="bold"), height=42, width=200,
            command=self._trigger_file_selection
        )
        self.btn_select.pack(pady=10)
        
        self.status_hint = ctk.CTkLabel(
            self.action_frame, text="Supports executables, scripts, archives and document files.",
            font=ctk.CTkFont(family="Inter", size=11), text_color="#64748b"
        )
        self.status_hint.pack()

        # 2. Result Detail Area (hidden initially)
        self.result_frame = ctk.CTkFrame(self.container, fg_color="transparent")
        # Layout for results is dynamically populated upon scan completion

    def _trigger_file_selection(self) -> None:
        """Opens a file selector dialog and starts background scan thread."""
        file_path = filedialog.askopenfilename(title="Select File to Scan")
        if file_path:
            self._start_scan(file_path)

    def _start_scan(self, file_path: str) -> None:
        # Hide Action Frame, show loading indicator
        self.action_frame.place_forget()
        
        self.loading_frame = ctk.CTkFrame(self.container, fg_color="transparent")
        self.loading_frame.place(relx=0.5, rely=0.5, anchor="center")
        
        loading_lbl = ctk.CTkLabel(
            self.loading_frame, text="Scanning File...",
            font=ctk.CTkFont(family="Inter", size=16, weight="bold"), text_color="#f8fafc"
        )
        loading_lbl.pack(pady=5)
        
        loading_file = ctk.CTkLabel(
            self.loading_frame, text=os.path.basename(file_path),
            font=ctk.CTkFont(family="Inter", size=12), text_color="#94a3b8"
        )
        loading_file.pack()

        # Spawn thread to avoid freezing UI
        t = threading.Thread(target=self._scan_worker, args=(file_path,), daemon=True)
        t.start()

    def _scan_worker(self, file_path: str) -> None:
        start_time_iso = datetime.datetime.now().isoformat()
        start_epoch = time.time()
        
        # Scan file
        res = self.scanner.scan_single_file(file_path)
        
        duration = round(time.time() - start_epoch, 4)
        res["duration"] = duration
        
        # Write single file scan to history
        clean = 1 if res["status"] == "Clean" else 0
        suspicious = 1 if res["status"] == "Suspicious" else 0
        infected = 1 if res["status"] == "Infected" else 0
        
        try:
            self.db.insert_scan_history(
                scan_type="Quick Scan",
                start_time=start_time_iso,
                end_time=datetime.datetime.now().isoformat(),
                total_files=1,
                clean_files=clean,
                suspicious_files=suspicious,
                infected_files=infected,
                duration=duration,
                average_speed=round(1 / max(0.001, duration), 2)
            )
        except Exception as e:
            print(f"Error logging quick scan: {e}")

        # Auto Save Report if enabled
        if self.app.config.auto_save_reports:
            try:
                stats = {
                    "scan_type": "Quick Scan",
                    "total_files": 1,
                    "clean_files": clean,
                    "suspicious_files": suspicious,
                    "infected_files": infected,
                    "duration": duration,
                    "average_speed": round(1 / max(0.001, duration), 2)
                }
                self.app.report_generator.generate_reports(stats, [res])
            except Exception as e:
                print(f"Error auto-saving report in quick scan: {e}")

        # Update GUI from main thread
        self.after(0, lambda: self._show_results(res))

    def _show_results(self, result: Dict[str, Any]) -> None:
        """Removes the loading elements and structures the properties view."""
        self.loading_frame.destroy()
        
        self.result_frame.destroy()  # clear old result frames
        self.result_frame = ctk.CTkFrame(self.container, fg_color="transparent")
        self.result_frame.pack(fill="both", expand=True, padx=30, pady=25)
        
        # Header Status Banner
        status = result["status"]
        status_bg = "#142e24"
        status_border = "#10b981"
        status_color = "#10b981"
        desc = "This file does not trigger any known signatures or heuristic checks."
        
        if status == "Suspicious":
            status_bg = "#2e2416"
            status_border = "#f59e0b"
            status_color = "#f59e0b"
            desc = f"WARNING: {result['threat_details']}"
        elif status == "Infected":
            status_bg = "#2d1a1d"
            status_border = "#ef4444"
            status_color = "#ef4444"
            desc = f"DANGER: Signature Match Found! Threat: {result['threat_details']}"
        elif status == "Error":
            status_bg = "#202938"
            status_border = "#64748b"
            status_color = "#94a3b8"
            desc = f"Scan failed: {result['threat_details']}"

        banner = ctk.CTkFrame(
            self.result_frame, fg_color=status_bg, border_color=status_border, border_width=1, corner_radius=8
        )
        banner.pack(fill="x", pady=(0, 20), ipady=8)
        
        lbl_status = ctk.CTkLabel(
            banner, text=f"SCAN STATUS: {status.upper()}", 
            font=ctk.CTkFont(family="Inter", size=14, weight="bold"), text_color=status_color
        )
        lbl_status.pack(anchor="w", padx=15, pady=(5, 2))
        
        lbl_desc = ctk.CTkLabel(
            banner, text=desc, font=ctk.CTkFont(family="Inter", size=12), text_color="#f8fafc",
            wraplength=600, justify="left"
        )
        lbl_desc.pack(anchor="w", padx=15, pady=(2, 5))

        # Details Fields Grid
        details_box = ctk.CTkFrame(self.result_frame, fg_color="transparent")
        details_box.pack(fill="x", pady=5)
        
        details_box.grid_columnconfigure(0, weight=1, minsize=100)
        details_box.grid_columnconfigure(1, weight=5)

        fields = [
            ("File Name", result["name"]),
            ("File Path", result["path"]),
            ("File Size", f"{result['size']:,} Bytes ({result['size']/1024:.2f} KB)"),
            ("File Type", result["type"]),
            ("SHA256 Hash", result["sha256"]),
            ("Scan Time", f"{result['duration']:.4f} seconds")
        ]
        
        for idx, (label, val) in enumerate(fields):
            lbl_name = ctk.CTkLabel(
                details_box, text=label, font=ctk.CTkFont(family="Inter", size=12, weight="bold"),
                text_color="#94a3b8", anchor="w"
            )
            lbl_name.grid(row=idx, column=0, padx=10, pady=6, sticky="w")
            
            # Make the SHA256 hash or Path selectable/monospaced
            font_family = "Courier New" if label == "SHA256 Hash" else "Inter"
            font_size = 11 if label == "SHA256 Hash" else 12
            text_color = "#f472b6" if label == "SHA256 Hash" else "#f8fafc"
            
            lbl_val = ctk.CTkLabel(
                details_box, text=val, font=ctk.CTkFont(family=font_family, size=font_size),
                text_color=text_color, anchor="w", wraplength=500, justify="left"
            )
            lbl_val.grid(row=idx, column=1, padx=10, pady=6, sticky="w")

        # Bottom Buttons
        btn_box = ctk.CTkFrame(self.result_frame, fg_color="transparent")
        btn_box.pack(fill="x", pady=(20, 0))

        btn_again = ctk.CTkButton(
            btn_box, text="Scan Another File", fg_color="#3b82f6", hover_color="#2563eb",
            font=ctk.CTkFont(family="Inter", size=12, weight="bold"), height=36, width=150,
            command=self._reset_page
        )
        btn_again.pack(side="left", padx=(0, 10))

        # Show notification trigger
        self.app.show_notification(f"File scan complete: {result['name']} ({status})", type="success" if status == "Clean" else "error")

    def _reset_page(self) -> None:
        """Resets quick scan frame state."""
        self.result_frame.pack_forget()
        self.action_frame.place(relx=0.5, rely=0.5, anchor="center")
