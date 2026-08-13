"""
Thread-safe Mutex Lock for MS Word COM Operations
Prevents concurrent Word COM calls and handles hung winword.exe processes.
"""

import threading
import os
import subprocess
import time

_com_lock = threading.Lock()

def acquire_com_lock():
    """Acquires the thread lock for COM operations."""
    _com_lock.acquire()

def release_com_lock():
    """Releases the thread lock for COM operations."""
    if _com_lock.locked():
        _com_lock.release()

class WordCOMLock:
    """Context manager for thread-safe Word COM operations."""
    def __enter__(self):
        acquire_com_lock()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        release_com_lock()

def cleanup_word_processes():
    """Terminates any stuck MS Word instances on Windows."""
    if os.name == 'nt':
        try:
            subprocess.run(
                ["taskkill", "/f", "/im", "winword.exe"],
                capture_output=True,
                text=True
            )
            time.sleep(1)
        except Exception as e:
            print(f"[LockUtil] Process cleanup notice: {e}")
