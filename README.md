# LiteGuard - Virus File Scanner

**LiteGuard** is a lightweight, modern, offline desktop antivirus file scanner built for educational and training purposes. It demonstrates key malware analysis techniques: SHA-256 signature database matching, Shannon entropy checking for packed binaries, and heuristic rule scanning.

The user interface is designed with **CustomTkinter** for a dark-themed visual experience, operating entirely on a background thread pool to prevent interface lockups.

---

## Architecture Overview

```mermaid
graph TD
    A[main.py: App Entry] --> B[gui/app.py: Core Shell]
    B --> C[gui/pages: Page Views]
    B --> D[config.py: Settings]
    B --> E[database/db_manager.py: SQLite DB]
    
    C -->|Requests Scan| F[core/scanner.py: Background Scanner]
    F -->|Computes Hash| G[SHA-256 Hashing]
    F -->|A. Check Signatures| H[core/signatures.json]
    F -->|B. Heuristic Scan| I[core/heuristic.py]
    
    I -->|Calculates Randomness| J[Shannon Entropy]
    I -->|Searches Binaries| K[Suspicious API Strings]
    
    F -->|Auto-Quarantine| L[core/quarantine.py]
    L -->|Isolate File Copy| M[quarantine/ Folder]
    L -->|Register Record| E
    
    F -->|Finished Scan| N[reports/report_generator.py]
    N -->|Generate HTML & CSV| O[reports/ Folder]
    N -->|Log History| E
```

---

## Directory Structure

```text
LiteGuard/
│
├── main.py                 # Application launcher & fallback asset builder
├── config.py               # JSON settings manager
├── requirements.txt        # PIP python package requirements
├── README.md               # Visual project documentation
│
├── gui/
│   ├── __init__.py
│   ├── app.py              # Main CTk Frame shell & layout
│   ├── components.py       # Custom Status Cards, Tables, & Alerts
│   └── pages/              # Window page frame classes
│       ├── __init__.py
│       ├── dashboard.py    # Analytics charts & shortcuts
│       ├── quick_scan.py   # Single file analysis details
│       ├── folder_scan.py  # Threaded recursive scans
│       ├── scan_history.py # SQLite scan logs list
│       ├── reports.py      # Generated HTML/CSV opener
│       ├── quarantine.py   # Isolated files restoration manager
│       ├── settings.py     # Theme & DB path editors
│       └── about.py        # Version, metadata & license page
│
├── core/
│   ├── __init__.py
│   ├── scanner.py          # Background thread pool scan engine
│   ├── heuristic.py        # Shannon Entropy & rule matcher
│   ├── quarantine.py       # File copy & naming isolation rules
│   └── signatures.json     # Offline virus hash database
│
├── database/
│   └── db_manager.py       # SQLite queries mapper
│
├── reports/                # Location of saved HTML & CSV reports
├── quarantine/             # Location of isolated threat copies (.quarantine)
├── logs/
│   └── scan.log            # Execution tracer logs file
└── assets/
    └── icon.ico            # Dynamic shield icon asset
```

---

## Features & Detection Methods

### 1. Signature-Based Detection
Calculates the **SHA-256** hash of files in 64KB blocks. The computed hash is compared to standard threat signatures stored in `core/signatures.json`. If a match occurs, the file is immediately flagged as `Infected` with the corresponding virus name.

### 2. Heuristic-Based Detection
If the signature check is clean, files are scanned for heuristic anomalies and flagged as `Suspicious` if:
* **High-Risk Extension**: Matches `.exe`, `.dll`, `.scr`, `.bat`, `.cmd`, `.vbs`, `.ps1`, or `.js`.
* **String Indicators**: Contains suspicious instructions or strings (e.g. `VirtualAlloc`, `WriteProcessMemory`, `CreateRemoteThread`, `cmd.exe`, `powershell`, `base64`, `rundll32`, `regsvr32`).
* **High Entropy (> 7.3)**: Calculates Shannon Entropy of bytes. High values signify compressed, packed, or encrypted executable code typical of payload wrappers.

### 3. Safety Isolation (Quarantine)
When threats are discovered, they are copied to the `quarantine/` folder and renamed with a `.quarantine` suffix. **Original files are never modified or deleted** to maintain system safety. Users can restore or permanently delete quarantine files via the GUI.

---

## Installation & Setup

### Prerequisites
* Python 3.12 (or 3.10+) installed.
* Standard Python libraries (Tkinter support required).

### Steps
1. **Clone or copy** the workspace directory:
   ```bash
   cd LiteGuard
   ```

2. **Create a virtual environment** (recommended):
   ```bash
   python -m venv venv
   source venv/bin/activate  # On macOS/Linux
   venv\Scripts\activate     # On Windows
   ```

3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Launch LiteGuard**:
   ```bash
   python main.py
   ```

---

## Packaging as Standalone Executable

To bundle the application into a single executable that runs without requiring Python, use **PyInstaller**:

1. Install PyInstaller:
   ```bash
   pip install pyinstaller
   ```

2. Run compilation command:
   ```bash
   pyinstaller --onefile --windowed --icon assets/icon.ico main.py
   ```

3. The compiled binary will be generated under the `dist/` directory as `main.exe`.

---

## Limitations

* **Offline Hashing**: The scanner has no active internet query capability.
* **No Real-Time Monitoring**: Scanning must be manually triggered. There is no active filesystem file shield monitoring kernel operations.
* **Basic Heuristics**: The simple string-matching rules and high entropy threshold can cause false positives (e.g. on compressed textures, zip files, or legitimate packed installers).
* **Educational Purpose**: LiteGuard is an offline instructional model and should not be used as the primary antivirus solution on any machine.
