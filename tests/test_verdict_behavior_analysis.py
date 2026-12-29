"""
Regression and verification tests for Dissect Verdict Pipeline and Behavioral Analysis Engine.

Verifies:
1. Benign recursive file discovery (e.g. file searcher / backup indexer) is classified as LIKELY BENIGN.
2. Benign AES cryptographic utility without destruction/extortion is classified as LIKELY BENIGN.
3. Unused imports (e.g. smtplib, socket) are identified as uninvoked capabilities and not mistaken for confirmed network transmission.
"""

import pytest
from backend.app.services.pipeline_service import PipelineService


def test_benign_recursive_file_discovery():
    """
    Test 1: A benign program that recursively lists files.
    Ensures that recursive filesystem discovery alone is not classified as malware.
    """
    code = '''
import os

def find_large_files(root_dir, min_size_mb=100):
    large_files = []
    min_bytes = min_size_mb * 1024 * 1024
    for root, dirs, files in os.walk(root_dir):
        for f in files:
            full_path = os.path.join(root, f)
            try:
                if os.path.getsize(full_path) >= min_bytes:
                    large_files.append((full_path, os.path.getsize(full_path)))
            except OSError:
                continue
    return large_files

if __name__ == '__main__':
    results = find_large_files('/home/user/documents')
    for path, size in results:
        print(f"{path}: {size} bytes")
'''
    result = PipelineService.execute_analysis(source_code=code, filename="disk_scanner.py")
    triage = result["threat_assessment"]

    assert triage["classification"] == "LIKELY BENIGN"
    assert triage["maliciousness_verdict"] == "LIKELY BENIGN"
    assert "Benign" in triage["threat_subtype"]
    # Even if recursive discovery capability is noted, verdict is benign
    assert triage["maliciousness_confidence"] in ("HIGH", "MEDIUM")


def test_benign_aes_encryption():
    """
    Test 2: A benign program that uses AES for legitimate encryption.
    Ensures the system does NOT flag every cryptographic program as malware.
    """
    code = '''
import os
from Crypto.Cipher import AES

def encrypt_user_note(plaintext: bytes, key: bytes) -> bytes:
    """Safely encrypts user note with AES-CBC without destroying or dropping ransom demands."""
    iv = os.urandom(16)
    cipher = AES.new(key, AES.MODE_CBC, iv)
    # Pad to 16-byte boundary
    pad_len = 16 - (len(plaintext) % 16)
    padded = plaintext + (bytes([pad_len]) * pad_len)
    ciphertext = cipher.encrypt(padded)
    return iv + ciphertext

def save_backup(filename: str, encrypted_data: bytes):
    with open(filename, 'wb') as f:
        f.write(encrypted_data)

if __name__ == '__main__':
    key = os.urandom(32)
    enc = encrypt_user_note(b"Confidential project notes", key)
    save_backup("notes.enc", enc)
    print("Backup stored securely.")
'''
    result = PipelineService.execute_analysis(source_code=code, filename="crypto_backup.py")
    triage = result["threat_assessment"]

    # Must NOT be classified as LIKELY MALICIOUS simply for using AES
    assert triage["classification"] == "LIKELY BENIGN"
    assert triage["maliciousness_verdict"] == "LIKELY BENIGN"
    assert triage["threat_subtype"] != "Ransomware"
    assert triage["threat_subtype"] != "Wiper"


def test_unused_smtp_import():
    """
    Test 3: A program containing unused SMTP / network imports.
    Ensures unused imports are treated as uninvoked capabilities and not mistaken for confirmed network transmission.
    """
    code = '''
import smtplib
import socket
import math

def calculate_hypotenuse(a, b):
    # Pure local math computation, never invokes smtplib or socket
    return math.sqrt(a * a + b * b)

def format_report(c):
    return "Hypotenuse length: " + str(c)

if __name__ == '__main__':
    ans = calculate_hypotenuse(3.0, 4.0)
    print(format_report(ans))
'''
    result = PipelineService.execute_analysis(source_code=code, filename="calc_with_imports.py")
    triage = result["threat_assessment"]

    assert triage["classification"] == "LIKELY BENIGN"
    # Check that smtplib was detected as an unused import
    unused = [u.get("module") if isinstance(u, dict) else u for u in triage.get("unused_imports", [])]
    assert any("smtplib" in str(u) for u in unused), f"smtplib should be in unused_imports: {unused}"

    # Verify no confirmed network transmission was claimed
    detailed = triage.get("detailed_findings", [])
    assert not any("network transmission" in f.get("behavior_name", "").lower() for f in detailed)
    assert not any("data exfiltration" in f.get("behavior_name", "").lower() for f in detailed)


