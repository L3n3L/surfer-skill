"""
冲浪者 Surfer - 让 AI 能够自主浏览网页的 MCP Skill
"""

__version__ = "0.1.0"

from .browser import BrowserManager
from .analyzer import PageAnalyzer
from .tools import (
    init_browser,
    navigate_to,
    analyze_page,
    get_element_info,
    find_elements,
    interact_element,
    take_screenshot,
    cleanup,
    wait_for_timeout,
    scroll_page,
    dismiss_popup,
    wait_for_element,
)

__all__ = [
    "BrowserManager",
    "PageAnalyzer",
    "init_browser",
    "navigate_to",
    "analyze_page",
    "get_element_info",
    "find_elements",
    "interact_element",
    "take_screenshot",
    "cleanup",
    "wait_for_timeout",
    "scroll_page",
    "dismiss_popup",
    "wait_for_element",
]
