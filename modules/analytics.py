"""
Analytics Module Wrapper
Re-exports analytics implementation for package compatibility.
"""

from analytics import (
    generate_analytics_data,
    export_dark_html_dashboard,
    HTML_OUTPUT_PATH
)

__all__ = ["generate_analytics_data", "export_dark_html_dashboard", "HTML_OUTPUT_PATH"]
