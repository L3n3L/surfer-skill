"""
浏览器管理模块
负责任务：启动、配置、管理浏览器生命周期
"""
import asyncio
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
from dataclasses import dataclass

from playwright.async_api import async_playwright, Browser, BrowserContext, Page, Playwright

from .config import config


@dataclass
class BrowserState:
    """浏览器状态"""
    is_running: bool = False
    current_url: Optional[str] = None
    page_title: Optional[str] = None
    cookies: List[Dict] = None


class BrowserManager:
    """
    浏览器管理器
    负责：启动浏览器、创建页面、管理上下文、保存状态
    """
    
    def __init__(self, config_obj=None):
        self.config = config_obj or config.browser
        self.playwright: Optional[Playwright] = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.state = BrowserState()
        self._screenshot_counter = 0
    
    async def start(self) -> "BrowserManager":
        """启动浏览器"""
        if self.playwright is None:
            self.playwright = await async_playwright().start()
        
        if self.browser is None:
            launch_options = {
                "headless": self.config.headless,
                "slow_mo": self.config.slow_mo,
            }
            
            # 如果指定了用户代理
            if self.config.user_agent:
                launch_options["user_agent"] = self.config.user_agent
            
            self.browser = await self.playwright.chromium.launch(**launch_options)
            self.state.is_running = True
        
        return self
    
    async def create_context(self, storage_state: Optional[str] = None) -> BrowserContext:
        """创建浏览器上下文"""
        context_options = {
            "viewport": {
                "width": self.config.viewport_width,
                "height": self.config.viewport_height
            },
            "viewport": {"width": 1920, "height": 1080},
            "ignore_https_errors": True,
        }
        
        # 加载已保存的登录状态
        if storage_state and Path(storage_state).exists():
            context_options["storage_state"] = storage_state
        
        self.context = await self.browser.new_context(**context_options)
        
        # 设置默认超时
        self.context.set_default_timeout(self.config.timeout)
        
        return self.context
    
    async def create_page(self) -> Page:
        """创建新页面"""
        if self.context is None:
            await self.create_context()
        
        self.page = await self.context.new_page()
        self._setup_page_listeners()
        return self.page
    
    def _setup_page_listeners(self):
        """设置页面监听器"""
        if self.page:
            # 监听请求失败
            self.page.on("requestfailed", lambda request: print(f"请求失败: {request.url}"))
            
            # 监听控制台消息
            self.page.on("console", lambda msg: print(f"[浏览器控制台] {msg.type}: {msg.text}"))
    
    async def navigate(self, url: str, wait_until: str = "networkidle") -> Page:
        """
        导航到指定 URL
        
        Args:
            url: 目标网址
            wait_until: 等待策略
                - load: 等待 load 事件
                - domcontentloaded: 等待 DOMContentLoaded
                - networkidle: 等待网络空闲（推荐）
                - commit: 等待导航开始
        
        Returns:
            Page 对象
        """
        if self.page is None:
            await self.create_page()
        
        self.state.current_url = url
        response = await self.page.goto(url, wait_until=wait_until)
        
        # 更新状态
        self.state.page_title = await self.page.title()
        
        return self.page
    
    async def take_screenshot(self, name: Optional[str] = None, full_page: bool = False) -> str:
        """
        截图
        
        Args:
            name: 文件名（不含扩展名）
            full_page: 是否截取整个页面
        
        Returns:
            截图文件路径
        """
        Path(self.config.screenshot_dir).mkdir(parents=True, exist_ok=True)
        
        if name is None:
            self._screenshot_counter += 1
            name = f"screenshot_{int(time.time())}_{self._screenshot_counter}"
        
        filepath = Path(self.config.screenshot_dir) / f"{name}.png"
        await self.page.screenshot(path=str(filepath), full_page=full_page)
        
        return str(filepath)
    
    async def save_storage_state(self, path: str) -> str:
        """保存登录状态"""
        Path(self.config.storage_state_dir).mkdir(parents=True, exist_ok=True)
        filepath = Path(self.config.storage_state_dir) / path
        
        if self.context:
            state = await self.context.storage_state()
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(state, f, ensure_ascii=False, indent=2)
        
        return str(filepath)
    
    async def load_storage_state(self, path: str) -> Dict:
        """加载登录状态"""
        filepath = Path(self.config.storage_state_dir) / path
        
        if filepath.exists():
            with open(filepath, "r", encoding="utf-8") as f:
                return json.load(f)
        return {}
    
    async def get_cookies(self) -> List[Dict]:
        """获取当前页面的 cookies"""
        if self.context:
            return await self.context.cookies()
        return []
    
    async def set_cookies(self, cookies: List[Dict]):
        """设置 cookies"""
        if self.context:
            await self.context.add_cookies(cookies)
    
    async def evaluate(self, expression: str) -> Any:
        """在页面中执行 JavaScript"""
        if self.page:
            return await self.page.evaluate(expression)
        return None
    
    async def get_page_info(self) -> Dict[str, Any]:
        """获取页面基本信息"""
        if self.page is None:
            return {}
        
        return {
            "url": self.page.url,
            "title": await self.page.title(),
            "viewport_size": self.page.viewport_size,
            "content": await self.page.content(),
        }
    
    async def wait_for_selector(self, selector: str, timeout: Optional[int] = None) -> bool:
        """等待元素出现"""
        try:
            await self.page.wait_for_selector(selector, timeout=timeout or self.config.timeout)
            return True
        except Exception:
            return False
    
    async def close_page(self):
        """关闭当前页面"""
        if self.page:
            await self.page.close()
            self.page = None
    
    async def stop(self):
        """停止浏览器"""
        if self.page:
            await self.page.close()
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
        
        self.state.is_running = False
        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None


# 全局实例
_browser_manager: Optional[BrowserManager] = None


async def get_browser_manager() -> BrowserManager:
    """获取或创建全局浏览器管理器"""
    global _browser_manager
    if _browser_manager is None:
        _browser_manager = BrowserManager()
    return _browser_manager


async def cleanup_browser():
    """清理全局浏览器管理器"""
    global _browser_manager
    if _browser_manager:
        await _browser_manager.stop()
        _browser_manager = None
