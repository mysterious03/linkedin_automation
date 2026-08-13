"""
History Module Wrapper
Provides history lookup and tracking helper methods.
"""

from modules.database import (
    load_history, 
    save_history, 
    add_history_record, 
    is_already_contacted,
    HISTORY_CSV
)

__all__ = ["load_history", "save_history", "add_history_record", "is_already_contacted", "HISTORY_CSV"]
