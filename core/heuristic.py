import os
import math
from typing import Tuple, List

class HeuristicScanner:
    """Implements heuristic rules to analyze files for suspicious characteristics."""

    HIGH_RISK_EXTENSIONS = {
        ".exe", ".dll", ".scr", ".bat", ".cmd", ".vbs", ".ps1", ".js"
    }

    SUSPICIOUS_STRINGS = [
        b"virtualalloc", 
        b"writeprocessmemory", 
        b"createremotethread",
        b"cmd.exe", 
        b"powershell", 
        b"base64", 
        b"rundll32", 
        b"regsvr32"
    ]

    def __init__(self, entropy_threshold: float = 7.3) -> None:
        self.entropy_threshold = entropy_threshold

    def calculate_entropy(self, file_path: str) -> float:
        """Calculates the Shannon Entropy of a file (value between 0.0 and 8.0).
        
        High entropy (>7.3) suggests packing, encryption, or compression.
        """
        if not os.path.exists(file_path):
            return 0.0
        
        total_len = os.path.getsize(file_path)
        if total_len == 0:
            return 0.0

        counts = [0] * 256
        try:
            with open(file_path, 'rb') as f:
                while True:
                    chunk = f.read(65536)  # 64 KB chunks
                    if not chunk:
                        break
                    for byte in chunk:
                        counts[byte] += 1
        except Exception:
            return 0.0

        entropy = 0.0
        for count in counts:
            if count > 0:
                p = count / total_len
                entropy -= p * math.log2(p)
                
        return entropy

    def scan_for_strings(self, file_path: str) -> List[str]:
        """Scans the file for suspicious API strings or commands.
        
        Reads in chunks with a small overlap to ensure words split across 
        boundaries are detected without loading the whole file into memory.
        """
        detected = []
        if not os.path.exists(file_path) or os.path.getsize(file_path) == 0:
            return detected

        chunk_size = 65536
        overlap = 32  # Longer than our longest search string ("writeprocessmemory" = 18)
        
        try:
            with open(file_path, 'rb') as f:
                prev_chunk = b""
                while True:
                    chunk = f.read(chunk_size)
                    if not chunk:
                        break
                        
                    combined = prev_chunk + chunk
                    lower_combined = combined.lower()
                    
                    for pattern in self.SUSPICIOUS_STRINGS:
                        pattern_str = pattern.decode('ascii')
                        if pattern_str not in detected and pattern in lower_combined:
                            detected.append(pattern_str)
                            
                    prev_chunk = chunk[-overlap:] if len(chunk) >= overlap else chunk
        except Exception:
            pass
            
        return detected

    def analyze(self, file_path: str) -> Tuple[bool, List[str]]:
        """Analyzes a file using heuristic rules.
        
        Returns:
            Tuple[bool, List[str]]: (is_suspicious, reasons)
        """
        reasons = []
        
        # 1. Check Extension
        _, ext = os.path.splitext(file_path)
        ext = ext.lower()
        if ext in self.HIGH_RISK_EXTENSIONS:
            reasons.append(f"Suspicious Extension ({ext})")
            
        # 2. Check Suspicious Strings
        found_strings = self.scan_for_strings(file_path)
        if found_strings:
            reasons.append(f"Suspicious Strings: {', '.join(found_strings)}")
            
        # 3. Check Entropy
        entropy = self.calculate_entropy(file_path)
        if entropy > self.entropy_threshold:
            reasons.append(f"High Entropy ({entropy:.2f} > {self.entropy_threshold})")
            
        is_suspicious = len(reasons) > 0
        return is_suspicious, reasons
