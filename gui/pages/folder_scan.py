import customtkinter as ctk
import os
import datetime
from tkinter import filedialog
from typing import Any, Dict, List
from gui.components import ScrollableTable

class FolderScanPage(ctk.CTkFrame):
    """Provides UI controls for scanning a directory.
    
    Integrates with core.scanner's thread worker, receiving live updates
    for progress bars, counts, scan speed, and threat details.
    """

    def __init__(self, master: Any, app_instance: Any) -> None:
        super().__init__(master, fg_color="#0f172a")
        self.app = app_instance
        self.scanner = app_instance.scanner
        self.db = app_instance.db_manager
        
        self.current_folder = ""
        self.results_data: List[Dict[str, Any]] = []

        self._setup_layout()

    def _setup_layout(self) -> None:
        # Title Header
        title_lbl = ctk.CTkLabel(
            self, text="Folder Scan", 
            font=ctk.CTkFont(family="Inter", size=24, weight="bold"),
            text_color="#f8fafc", anchor="w"
        )
        title_lbl.pack(fill="x", padx=30, pady=(25, 10))

        # Main containing frame
        self.container = ctk.CTkFrame(self, fg_color="#1e293b", border_color="#334155", border_width=1, corner_radius=12)
        self.container.pack(fill="both", expand=True, padx=30, pady=(0, 30))

        # View 1: Selector Screen
        self.selector_frame = ctk.CTkFrame(self.container, fg_color="transparent")
        self.selector_frame.place(relx=0.5, rely=0.5, anchor="center")

        self.btn_select = ctk.CTkButton(
            self.selector_frame, text="Select Folder to Scan", fg_color="#10b981", hover_color="#059669",
            font=ctk.CTkFont(family="Inter", size=14, weight="bold"), height=42, width=220,
            command=self._select_folder
        )
        self.btn_select.pack(pady=10)

        self.lbl_hint = ctk.CTkLabel(
            self.selector_frame, text="LiteGuard will recursively scan all subfolders in the selected directory.",
            font=ctk.CTkFont(family="Inter", size=11), text_color="#64748b"
        )
        self.lbl_hint.pack()

        # View 2: Progress Screen (hidden initially)
        self.progress_frame = ctk.CTkFrame(self.container, fg_color="transparent")
        
        # View 3: Results Screen (hidden initially)
        self.results_frame = ctk.CTkFrame(self.container, fg_color="transparent")

    def _select_folder(self) -> None:
        folder = filedialog.askdirectory(title="Select Folder to Scan")
        if folder:
            self.current_folder = folder
            self._start_folder_scan()

    def _start_folder_scan(self) -> None:
        # Hide selector view
        self.selector_frame.place_forget()
        
        # Setup and show Progress View
        self.progress_frame.destroy()
        self.progress_frame = ctk.CTkFrame(self.container, fg_color="transparent")
        self.progress_frame.pack(fill="both", expand=True, padx=30, pady=30)

        lbl_folder = ctk.CTkLabel(
            self.progress_frame, text=f"Scanning: {self.current_folder}",
            font=ctk.CTkFont(family="Inter", size=14, weight="bold"), text_color="#f8fafc", anchor="w"
        )
        lbl_folder.pack(fill="x", pady=(0, 15))

        # Progress bar
        self.progress_bar = ctk.CTkProgressBar(self.progress_frame, fg_color="#334155", progress_color="#3b82f6")
        self.progress_bar.set(0)
        self.progress_bar.pack(fill="x", pady=10)

        # Labels row
        self.lbl_percentage = ctk.CTkLabel(
            self.progress_frame, text="Preparing scan...",
            font=ctk.CTkFont(family="Inter", size=12, weight="bold"), text_color="#3b82f6", anchor="w"
        )
        self.lbl_percentage.pack(fill="x")

        # Stats counters box
        stats_box = ctk.CTkFrame(self.progress_frame, fg_color="#1a2230", corner_radius=8)
        stats_box.pack(fill="x", pady=15, ipady=10)
        stats_box.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.cnt_total = self._create_stat_counter(stats_box, 0, "Files Scanned", "0", "#f8fafc")
        self.cnt_clean = self._create_stat_counter(stats_box, 1, "Clean", "0", "#10b981")
        self.cnt_suspicious = self._create_stat_counter(stats_box, 2, "Suspicious", "0", "#f59e0b")
        self.cnt_infected = self._create_stat_counter(stats_box, 3, "Infected", "0", "#ef4444")

        # Current scanning file path
        self.lbl_current_file = ctk.CTkLabel(
            self.progress_frame, text="",
            font=ctk.CTkFont(family="Courier New", size=10), text_color="#94a3b8", anchor="w",
            wraplength=600, justify="left"
        )
        self.lbl_current_file.pack(fill="x", pady=10)

        # Cancel button
        self.btn_cancel = ctk.CTkButton(
            self.progress_frame, text="Cancel Scan", fg_color="#ef4444", hover_color="#dc2626",
            font=ctk.CTkFont(family="Inter", size=12, weight="bold"), height=36, width=120,
            command=self.scanner.cancel_scan
        )
        self.btn_cancel.pack(anchor="center", pady=15)

        # Let the config update scan thread counts
        self.scanner.num_threads = self.app.config.scan_threads

        # Start scanning in background
        self.scanner.scan_directory(
            folder_path=self.current_folder,
            progress_callback=self._on_scan_progress,
            finished_callback=self._on_scan_finished
        )

    def _create_stat_counter(self, parent: ctk.CTkFrame, column: int, label: str, val: str, color: str) -> ctk.CTkLabel:
        """Helper to draw metric boxes inside progress layout."""
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid(row=0, column=column, sticky="nsew")
        
        lbl_val = ctk.CTkLabel(
            frame, text=val, font=ctk.CTkFont(family="Inter", size=20, weight="bold"), text_color=color
        )
        lbl_val.pack()
        
        lbl_lbl = ctk.CTkLabel(
            frame, text=label, font=ctk.CTkFont(family="Inter", size=11), text_color="#64748b"
        )
        lbl_lbl.pack()
        
        return lbl_val

    def _on_scan_progress(self, progress: Dict[str, Any]) -> None:
        """Invoked from background thread during directory iteration."""
        # Transfer execution back to TKinter main thread
        self.after(0, lambda: self._update_progress_ui(progress))

    def _update_progress_ui(self, p: Dict[str, Any]) -> None:
        if not self.scanner.is_scanning():
            return
            
        phase = p["phase"]
        scanned = p["scanned_count"]
        total = p["total_count"]
        
        if phase == "indexing":
            self.lbl_percentage.configure(text="Analyzing structure, indexing files...")
            return

        if total > 0:
            percentage = min(1.0, scanned / total)
            self.progress_bar.set(percentage)
            self.lbl_percentage.configure(
                text=f"Scanning files: {int(percentage * 100)}% ({scanned}/{total}) — Speed: {p['speed']} files/sec"
            )
        else:
            self.lbl_percentage.configure(text=f"Scanning files: {scanned} completed...")

        self.cnt_total.configure(text=str(scanned))
        self.cnt_clean.configure(text=str(p["clean_count"]))
        self.cnt_suspicious.configure(text=str(p["suspicious_count"]))
        self.cnt_infected.configure(text=str(p["infected_count"]))
        
        # Display current file path (truncate in middle for UI safety)
        filepath = p["current_file"]
        if len(filepath) > 80:
            filepath = filepath[:30] + "..." + filepath[-47:]
        self.lbl_current_file.configure(text=f"File: {filepath}")

    def _on_scan_finished(self, db_id: int, stats: Dict[str, Any], results: List[Dict[str, Any]]) -> None:
        """Invoked from scanner background thread upon completion."""
        # Transfer execution to main thread
        self.after(0, lambda: self._show_results(db_id, stats, results))

    def _show_results(self, db_id: int, stats: Dict[str, Any], results: List[Dict[str, Any]]) -> None:
        self.progress_frame.pack_forget()
        
        self.results_frame.destroy()
        self.results_frame = ctk.CTkFrame(self.container, fg_color="transparent")
        self.results_frame.pack(fill="both", expand=True, padx=30, pady=20)
        
        # Result Header Banner
        is_cancelled = stats["cancelled"]
        infected = stats["infected_files"]
        suspicious = stats["suspicious_files"]
        
        status_color = "#10b981"
        status_text = "SCAN CLEAN"
        banner_bg = "#142e24"
        banner_border = "#10b981"
        banner_desc = f"Scan completed successfully. Scanned {stats['total_files']} files. No threats detected."

        if is_cancelled:
            status_color = "#94a3b8"
            status_text = "SCAN CANCELLED"
            banner_bg = "#202938"
            banner_border = "#64748b"
            banner_desc = f"Scan aborted by user. Checked {stats['total_files']} files before stopping."
        elif infected > 0:
            status_color = "#ef4444"
            status_text = "THREATS DETECTED"
            banner_bg = "#2d1a1d"
            banner_border = "#ef4444"
            banner_desc = f"DANGER: {infected} Infected files detected! Review details below."
        elif suspicious > 0:
            status_color = "#f59e0b"
            status_text = "SUSPICIOUS THREATS FOUND"
            banner_bg = "#2e2416"
            banner_border = "#f59e0b"
            banner_desc = f"WARNING: {suspicious} files flagged as suspicious by heuristic engine."

        banner = ctk.CTkFrame(self.results_frame, fg_color=banner_bg, border_color=banner_border, border_width=1, corner_radius=8)
        banner.pack(fill="x", pady=(0, 15), ipady=8)
        
        lbl_status = ctk.CTkLabel(
            banner, text=status_text, font=ctk.CTkFont(family="Inter", size=14, weight="bold"), text_color=status_color
        )
        lbl_status.pack(anchor="w", padx=15, pady=(5, 2))
        
        lbl_desc = ctk.CTkLabel(
            banner, text=banner_desc, font=ctk.CTkFont(family="Inter", size=12), text_color="#f8fafc",
            justify="left"
        )
        lbl_desc.pack(anchor="w", padx=15, pady=(2, 5))

        # Statistics details row
        stats_details = ctk.CTkLabel(
            self.results_frame, 
            text=f"Total: {stats['total_files']} | Clean: {stats['clean_files']} | Suspicious: {stats['suspicious_files']} | Infected: {stats['infected_files']} | Duration: {stats['duration']:.2f}s | Speed: {stats['average_speed']:.1f} F/s",
            font=ctk.CTkFont(family="Inter", size=11, weight="bold"), text_color="#94a3b8"
        )
        stats_details.pack(anchor="w", pady=(0, 10))

        # Filter out clean files to only list threat detections, or list all if nothing was flagged
        threats_list = [r for r in results if r["status"] in ("Infected", "Suspicious")]
        
        lbl_list_title = ctk.CTkLabel(
            self.results_frame, 
            text="Flagged Detections" if threats_list else "Scanned Files Summary",
            font=ctk.CTkFont(family="Inter", size=13, weight="bold"), text_color="#f8fafc"
        )
        lbl_list_title.pack(anchor="w", pady=(5, 5))

        # Show Table
        headers = ["File Name", "Status", "Reason / Signature Match", "File Path"]
        self.table = ScrollableTable(self.results_frame, headers=headers, column_widths=[140, 90, 220, 200], height=180)
        self.table.pack(fill="both", expand=True)

        display_list = threats_list if threats_list else results[:50]  # Cap at 50 if clean to prevent UI overload
        
        for item in display_list:
            status_badge = self.table.create_status_badge(item["status"])
            self.table.add_row([
                item["name"],
                status_badge,
                item["threat_details"] or "Clean",
                item["path"]
            ])

        if not display_list:
            lbl_empty = ctk.CTkLabel(
                self.table, text="No files were scanned in this folder.", 
                font=ctk.CTkFont(family="Inter", size=12), text_color="#64748b"
            )
            lbl_empty.pack(pady=20)

        # Bottom Buttons
        btn_box = ctk.CTkFrame(self.results_frame, fg_color="transparent")
        btn_box.pack(fill="x", pady=(15, 0))

        btn_reset = ctk.CTkButton(
            btn_box, text="Start New Scan", fg_color="#10b981", hover_color="#059669",
            font=ctk.CTkFont(family="Inter", size=12, weight="bold"), height=36, width=140,
            command=self._reset_page
        )
        btn_reset.pack(side="left", padx=(0, 10))

        # Generate reports automatically if enabled
        if self.app.config.auto_save_reports and results:
            try:
                report_paths = self.app.report_generator.generate_reports(stats, results)
                # Show clickable/notice to view
                btn_report = ctk.CTkButton(
                    btn_box, text="View Report", fg_color="#3b82f6", hover_color="#2563eb",
                    font=ctk.CTkFont(family="Inter", size=12, weight="bold"), height=36, width=140,
                    command=lambda: self.app.show_page("reports")
                )
                btn_report.pack(side="left")
                self.app.show_notification("Scan complete. HTML & CSV reports auto-saved.", type="success")
            except Exception as e:
                print(f"Error auto-saving report: {e}")
        else:
            self.app.show_notification("Scan complete.", type="success" if not threats_list else "error")

    def _reset_page(self) -> None:
        self.results_frame.pack_forget()
        self.selector_frame.place(relx=0.5, rely=0.5, anchor="center")
