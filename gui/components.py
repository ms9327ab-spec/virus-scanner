import customtkinter as ctk
from typing import List, Dict, Any, Callable, Optional, Union

class StatusCard(ctk.CTkFrame):
    """A premium status card showing metric values, titles, and colored side indicators."""
    
    def __init__(self, master: Any, title: str, value: Union[str, int], 
                 accent_color: str = "#3b82f6", **kwargs) -> None:
        super().__init__(master, fg_color="#1e293b", border_color="#334155", border_width=1, corner_radius=12, **kwargs)
        
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Left color bar accent
        self.accent_bar = ctk.CTkFrame(
            self, width=6, height=80, fg_color=accent_color, corner_radius=3
        )
        self.accent_bar.grid(row=0, column=0, rowspan=2, padx=(10, 5), pady=12, sticky="ns")

        # Value Label
        self.val_label = ctk.CTkLabel(
            self, text=str(value), font=ctk.CTkFont(family="Inter", size=26, weight="bold"),
            text_color="#f8fafc", anchor="w"
        )
        self.val_label.grid(row=0, column=1, padx=(10, 15), pady=(12, 2), sticky="ew")

        # Title Label
        self.title_label = ctk.CTkLabel(
            self, text=title, font=ctk.CTkFont(family="Inter", size=12, weight="normal"),
            text_color="#94a3b8", anchor="w"
        )
        self.title_label.grid(row=1, column=1, padx=(10, 15), pady=(2, 12), sticky="ew")

    def update_value(self, value: Union[str, int]) -> None:
        """Dynamically updates the displayed value in the card."""
        self.val_label.configure(text=str(value))


class ScrollableTable(ctk.CTkScrollableFrame):
    """A high-performance scrollable table component supporting headers and custom cells."""

    def __init__(self, master: Any, headers: List[str], column_widths: List[int], **kwargs) -> None:
        super().__init__(master, fg_color="#0f172a", label_fg_color="#0f172a", **kwargs)
        self.headers = headers
        self.column_widths = column_widths
        self.rows: List[ctk.CTkFrame] = []
        self._setup_headers()

    def _setup_headers(self) -> None:
        """Sets up static table headers."""
        header_frame = ctk.CTkFrame(self, fg_color="#1e293b", corner_radius=8, height=36)
        header_frame.pack(fill="x", pady=(0, 8), ipady=4)
        
        for idx, (header, width) in enumerate(zip(self.headers, self.column_widths)):
            # Set grid columns proportional to widths
            header_frame.grid_columnconfigure(idx, minsize=width, weight=1)
            
            lbl = ctk.CTkLabel(
                header_frame, text=header.upper(), 
                font=ctk.CTkFont(family="Inter", size=10, weight="bold"),
                text_color="#94a3b8", anchor="w"
            )
            lbl.grid(row=0, column=idx, padx=12, pady=6, sticky="ew")

    def clear(self) -> None:
        """Clears all table rows (leaves headers untouched)."""
        for row in self.rows:
            row.destroy()
        self.rows.clear()

    def add_row(self, cells_data: List[Any], row_click_callback: Optional[Callable[[], None]] = None) -> ctk.CTkFrame:
        """Adds a data row to the table.
        
        cells_data is a list of either strings/numbers or UI Widgets.
        """
        bg_color = "#1e293b" if len(self.rows) % 2 == 0 else "#1e293b" # Could toggle colors
        
        row_frame = ctk.CTkFrame(
            self, fg_color="#1e293b", border_color="#334155", border_width=1,
            corner_radius=8, height=44
        )
        row_frame.pack(fill="x", pady=3, ipady=4)
        
        for idx, (cell, width) in enumerate(zip(cells_data, self.column_widths)):
            row_frame.grid_columnconfigure(idx, minsize=width, weight=1)
            
            if isinstance(cell, (ctk.CTkLabel, ctk.CTkButton, ctk.CTkFrame)):
                # Embed direct widget
                cell.master = row_frame
                cell.grid(in_=row_frame, row=0, column=idx, padx=12, pady=6, sticky="ew")
            else:
                # Render text label
                text = str(cell)
                # Shorten long text if necessary
                if len(text) > 40 and idx != len(cells_data) - 1: # truncate paths in the middle of lists
                     text = text[:15] + "..." + text[-22:]
                     
                lbl = ctk.CTkLabel(
                    row_frame, text=text, 
                    font=ctk.CTkFont(family="Inter", size=12),
                    text_color="#f8fafc", anchor="w"
                )
                lbl.grid(row=0, column=idx, padx=12, pady=6, sticky="ew")
                
                if row_click_callback:
                    lbl.bind("<Button-1>", lambda e: row_click_callback())
                    
        if row_click_callback:
            row_frame.bind("<Button-1>", lambda e: row_click_callback())
            
        self.rows.append(row_frame)
        return row_frame

    def create_status_badge(self, text: str) -> ctk.CTkFrame:
        """Helper to create a colorful status badge widget."""
        badge = ctk.CTkFrame(self, corner_radius=20, border_width=1)
        
        if text == "Clean":
            badge.configure(fg_color="#142e24", border_color="#10b981")
            text_color = "#10b981"
        elif text == "Suspicious":
            badge.configure(fg_color="#2e2416", border_color="#f59e0b")
            text_color = "#f59e0b"
        elif text == "Infected":
            badge.configure(fg_color="#2d1a1d", border_color="#ef4444")
            text_color = "#ef4444"
        else:
            badge.configure(fg_color="#202938", border_color="#64748b")
            text_color = "#94a3b8"
            
        lbl = ctk.CTkLabel(
            badge, text=text.upper(), font=ctk.CTkFont(family="Inter", size=10, weight="bold"),
            text_color=text_color, anchor="center"
        )
        lbl.pack(padx=8, pady=2)
        return badge


class NotificationToast(ctk.CTkFrame):
    """An alert notification widget that floats in and out of the UI."""
    
    def __init__(self, master: Any, message: str, type: str = "success", **kwargs) -> None:
        bg = "#10b981" if type == "success" else "#ef4444" if type == "error" else "#3b82f6"
        super().__init__(master, fg_color=bg, corner_radius=8, **kwargs)
        
        self.lbl = ctk.CTkLabel(
            self, text=message, font=ctk.CTkFont(family="Inter", size=13, weight="medium"),
            text_color="#ffffff", anchor="center"
        )
        self.lbl.pack(padx=20, pady=10)
        
    def show(self, duration_ms: int = 3000) -> None:
        """Places and eventually hides the toast message."""
        self.place(relx=0.5, rely=0.05, anchor="n")
        self.after(duration_ms, self.destroy)
