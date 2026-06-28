import os
import csv
import datetime
from typing import List, Dict, Any
from database.db_manager import DatabaseManager

class ReportGenerator:
    """Generates structured CSV and beautifully styled HTML scan reports."""

    def __init__(self, reports_dir: str, db_manager: DatabaseManager) -> None:
        self.reports_dir = os.path.abspath(reports_dir)
        self.db_manager = db_manager
        self._ensure_reports_dir()

    def _ensure_reports_dir(self) -> None:
        """Ensures that the reports directory exists."""
        if not os.path.exists(self.reports_dir):
            os.makedirs(self.reports_dir, exist_ok=True)

    def generate_reports(self, scan_stats: Dict[str, Any], scan_results: List[Dict[str, Any]]) -> Dict[str, str]:
        """Generates both CSV and HTML reports and registers them in the database.
        
        Returns:
            Dict[str, str] mapping 'csv' and 'html' to their respective file paths.
        """
        paths = {}
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        date_str = datetime.datetime.now().strftime("%Y-%m-%d")
        time_str = datetime.datetime.now().strftime("%H:%M:%S")
        
        # 1. Generate CSV Report
        csv_filename = f"scan_report_{timestamp}.csv"
        csv_path = os.path.join(self.reports_dir, csv_filename)
        try:
            with open(csv_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                # Header info
                writer.writerow(["LiteGuard Scan Report"])
                writer.writerow(["Date", date_str])
                writer.writerow(["Time", time_str])
                writer.writerow(["Scan Type", scan_stats.get("scan_type", "Unknown")])
                writer.writerow(["Duration (seconds)", scan_stats.get("duration", 0.0)])
                writer.writerow(["Total Files", scan_stats.get("total_files", 0)])
                writer.writerow(["Clean Files", scan_stats.get("clean_files", 0)])
                writer.writerow(["Suspicious Files", scan_stats.get("suspicious_files", 0)])
                writer.writerow(["Infected Files", scan_stats.get("infected_files", 0)])
                writer.writerow([])
                # Data headers
                writer.writerow(["File Name", "File Path", "Size (Bytes)", "SHA256", "Status", "Detection Details", "Scan Duration (s)"])
                # Data rows
                for res in scan_results:
                    writer.writerow([
                        res.get("name", ""),
                        res.get("path", ""),
                        res.get("size", 0),
                        res.get("sha256", ""),
                        res.get("status", ""),
                        res.get("threat_details", ""),
                        res.get("duration", 0.0)
                    ])
            
            paths["csv"] = csv_path
            
            # Register in SQLite database
            summary_str = f"Infected: {scan_stats.get('infected_files', 0)}, Suspicious: {scan_stats.get('suspicious_files', 0)}"
            self.db_manager.insert_report(
                date_time=f"{date_str} {time_str}",
                report_type="CSV",
                file_path=csv_path,
                total_files=scan_stats.get("total_files", 0),
                result_summary=summary_str
            )
        except Exception as e:
            print(f"Error generating CSV report: {e}")

        # 2. Generate HTML Report
        html_filename = f"scan_report_{timestamp}.html"
        html_path = os.path.join(self.reports_dir, html_filename)
        try:
            html_content = self._build_html_content(date_str, time_str, scan_stats, scan_results)
            with open(html_path, "w", encoding="utf-8") as f:
                f.write(html_content)
                
            paths["html"] = html_path
            
            # Register in SQLite database
            self.db_manager.insert_report(
                date_time=f"{date_str} {time_str}",
                report_type="HTML",
                file_path=html_path,
                total_files=scan_stats.get("total_files", 0),
                result_summary=summary_str
            )
        except Exception as e:
            print(f"Error generating HTML report: {e}")

        return paths

    def _build_html_content(self, date_str: str, time_str: str, 
                            stats: Dict[str, Any], results: List[Dict[str, Any]]) -> str:
        """Constructs a responsive, highly-styled HTML report string."""
        
        # Build results rows
        rows_html = ""
        for res in results:
            status = res.get("status", "Clean")
            status_class = "status-clean"
            if status == "Infected":
                status_class = "status-infected"
            elif status == "Suspicious":
                status_class = "status-suspicious"
                
            rows_html += f"""
            <tr>
                <td><strong>{res.get('name', '')}</strong></td>
                <td class="text-muted">{res.get('path', '')}</td>
                <td>{res.get('size', 0):,} B</td>
                <td><code>{res.get('sha256', '')}</code></td>
                <td><span class="badge {status_class}">{status}</span></td>
                <td>{res.get('threat_details', '')}</td>
                <td>{res.get('duration', 0.0):.4f}s</td>
            </tr>
            """
            
        if not results:
            rows_html = "<tr><td colspan='7' style='text-align: center;'>No files scanned</td></tr>"

        html_template = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>LiteGuard Scan Report</title>
    <style>
        :root {{
            --bg-color: #0f172a;
            --card-bg: #1e293b;
            --text-color: #f8fafc;
            --text-muted: #94a3b8;
            --primary: #3b82f6;
            --success: #10b981;
            --warning: #f59e0b;
            --danger: #ef4444;
            --border-color: #334155;
        }}
        
        * {{
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }}
        
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background-color: var(--bg-color);
            color: var(--text-color);
            padding: 40px 20px;
            line-height: 1.6;
        }}
        
        .container {{
            max-width: 1200px;
            margin: 0 auto;
        }}
        
        header {{
            margin-bottom: 40px;
            border-bottom: 2px solid var(--border-color);
            padding-bottom: 20px;
            display: flex;
            justify-content: space-between;
            align-items: flex-end;
        }}
        
        h1 {{
            font-size: 2.5rem;
            color: var(--primary);
            font-weight: 700;
            letter-spacing: -0.05em;
        }}
        
        .meta-info {{
            text-align: right;
            color: var(--text-muted);
            font-size: 0.95rem;
        }}
        
        /* Stats Dashboard Grid */
        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
            gap: 20px;
            margin-bottom: 40px;
        }}
        
        .card {{
            background-color: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 20px;
            text-align: center;
            box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.1);
        }}
        
        .card-val {{
            font-size: 2rem;
            font-weight: bold;
            margin-top: 5px;
        }}
        
        .card-label {{
            color: var(--text-muted);
            font-size: 0.85rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }}
        
        .total-scanned {{ border-left: 4px solid var(--primary); }}
        .clean {{ border-left: 4px solid var(--success); color: var(--success); }}
        .suspicious {{ border-left: 4px solid var(--warning); color: var(--warning); }}
        .infected {{ border-left: 4px solid var(--danger); color: var(--danger); }}
        .duration {{ border-left: 4px solid var(--text-muted); }}
        
        /* Results Table Section */
        .results-section {{
            background-color: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            overflow: hidden;
            box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.1);
        }}
        
        .results-title {{
            padding: 20px;
            font-size: 1.25rem;
            font-weight: bold;
            border-bottom: 1px solid var(--border-color);
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}
        
        .table-responsive {{
            overflow-x: auto;
        }}
        
        table {{
            width: 100%;
            border-collapse: collapse;
            text-align: left;
            font-size: 0.95rem;
        }}
        
        th {{
            background-color: rgba(255, 255, 255, 0.02);
            color: var(--text-muted);
            font-weight: 600;
            padding: 14px 20px;
            border-bottom: 1px solid var(--border-color);
            text-transform: uppercase;
            font-size: 0.8rem;
            letter-spacing: 0.05em;
        }}
        
        td {{
            padding: 14px 20px;
            border-bottom: 1px solid var(--border-color);
            vertical-align: middle;
            word-break: break-all;
        }}
        
        tr:hover {{
            background-color: rgba(255, 255, 255, 0.01);
        }}
        
        code {{
            background-color: rgba(0, 0, 0, 0.2);
            padding: 2px 6px;
            border-radius: 4px;
            font-family: monospace;
            font-size: 0.85rem;
            color: #f472b6;
        }}
        
        .badge {{
            display: inline-block;
            padding: 4px 8px;
            border-radius: 9999px;
            font-size: 0.75rem;
            font-weight: bold;
            text-transform: uppercase;
        }}
        
        .status-clean {{
            background-color: rgba(16, 185, 129, 0.1);
            color: var(--success);
            border: 1px solid rgba(16, 185, 129, 0.2);
        }}
        
        .status-suspicious {{
            background-color: rgba(245, 158, 11, 0.1);
            color: var(--warning);
            border: 1px solid rgba(245, 158, 11, 0.2);
        }}
        
        .status-infected {{
            background-color: rgba(239, 68, 68, 0.1);
            color: var(--danger);
            border: 1px solid rgba(239, 68, 68, 0.2);
        }}
        
        .text-muted {{
            color: var(--text-muted);
            font-size: 0.85rem;
        }}
        
        footer {{
            margin-top: 50px;
            text-align: center;
            color: var(--text-muted);
            font-size: 0.85rem;
            border-top: 1px solid var(--border-color);
            padding-top: 20px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <div>
                <h1>LiteGuard</h1>
                <p style="color: var(--text-muted);">Virus File Scanner — Scan Report</p>
            </div>
            <div class="meta-info">
                <p>Date: {date_str}</p>
                <p>Time: {time_str}</p>
                <p>Scan Type: {stats.get("scan_type", "Unknown")}</p>
            </div>
        </header>
        
        <!-- Summary Dashboard -->
        <section class="stats-grid">
            <div class="card total-scanned">
                <p class="card-label">Files Scanned</p>
                <p class="card-val">{stats.get("total_files", 0):,}</p>
            </div>
            <div class="card clean">
                <p class="card-label">Clean</p>
                <p class="card-val">{stats.get("clean_files", 0):,}</p>
            </div>
            <div class="card suspicious">
                <p class="card-label">Suspicious</p>
                <p class="card-val">{stats.get("suspicious_files", 0):,}</p>
            </div>
            <div class="card infected">
                <p class="card-label">Infected</p>
                <p class="card-val">{stats.get("infected_files", 0):,}</p>
            </div>
            <div class="card duration">
                <p class="card-label">Duration</p>
                <p class="card-val">{stats.get("duration", 0.0):.2f}s</p>
            </div>
        </section>
        
        <!-- Results Table -->
        <section class="results-section">
            <div class="results-title">
                <span>Scan Details</span>
                <span class="text-muted" style="font-size: 0.9rem; font-weight: normal;">
                    Average Scan Speed: {stats.get("average_speed", 0.0):.2f} files/sec
                </span>
            </div>
            <div class="table-responsive">
                <table>
                    <thead>
                        <tr>
                            <th>File Name</th>
                            <th>Path</th>
                            <th>Size</th>
                            <th>SHA256 Hash</th>
                            <th>Status</th>
                            <th>Detection Reason</th>
                            <th>Scan Time</th>
                        </tr>
                    </thead>
                    <tbody>
                        {rows_html}
                    </tbody>
                </table>
            </div>
        </section>
        
        <footer>
            <p>LiteGuard Educational Desktop Virus Scanner. Offline signature and simple heuristic scanner only.</p>
        </footer>
    </div>
</body>
</html>
"""
        return html_template
