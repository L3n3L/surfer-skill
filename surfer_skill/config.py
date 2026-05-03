"""
配置模块
管理浏览器、页面分析器的配置选项
"""
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class BrowserConfig:
    """浏览器配置"""
    headless: bool = False
    slow_mo: int = 0
    viewport_width: int = 1280
    viewport_height: int = 720
    timeout: int = 30000
    user_agent: Optional[str] = None
    screenshot_dir: str = "./screenshots"
    storage_state_dir: str = "./storage_states"


@dataclass
class AnalyzerConfig:
    """分析器配置"""
    max_elements: int = 100
    max_links: int = 50
    max_buttons: int = 30
    max_inputs: int = 20
    include_hidden: bool = False


@dataclass
class Config:
    """全局配置"""
    browser: BrowserConfig = field(default_factory=BrowserConfig)
    analyzer: AnalyzerConfig = field(default_factory=AnalyzerConfig)


# 全局配置实例
config = Config()
