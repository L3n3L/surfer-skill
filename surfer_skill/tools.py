"""
冲浪者工具函数模块 - 供大模型调用的核心 API
这是 Skill 的核心接口，大模型通过这些函数来控制浏览器和分析网页
"""
import asyncio
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from playwright.async_api import async_playwright, PlaywrightTimeout

from .browser import BrowserManager, get_browser_manager, cleanup_browser
from .analyzer import PageAnalyzer, PageStructure
from .script_generator import ScriptGenerator, GeneratedScript
from .executor import ScriptExecutor, ExecutionResult, StepResult
from .config import config


# ============================================================================
# 全局状态管理
# ============================================================================

_state = {
    "browser_manager": None,
    "current_page": None,
    "page_structure": None,
    "element_map": None,
    "generated_scripts": [],
}


# ============================================================================
# 浏览器控制工具
# ============================================================================

async def init_browser(
    headless: bool = False,
    viewport_width: int = 1280,
    viewport_height: int = 720,
    user_agent: Optional[str] = None,
    storage_state: Optional[str] = None
) -> Dict[str, Any]:
    """
    初始化浏览器
    
    Args:
        headless: 是否无头模式运行
        viewport_width: 视口宽度
        viewport_height: 视口高度
        user_agent: 自定义 User-Agent
        storage_state: 已保存的登录状态文件路径
    
    Returns:
        初始化结果 {"success": bool, "message": str}
    """
    try:
        browser_mgr = await get_browser_manager()
        browser_mgr.config.headless = headless
        browser_mgr.config.viewport_width = viewport_width
        browser_mgr.config.viewport_height = viewport_height
        browser_mgr.config.user_agent = user_agent
        
        await browser_mgr.start()
        await browser_mgr.create_context(storage_state)
        await browser_mgr.create_page()
        
        _state["browser_manager"] = browser_mgr
        _state["current_page"] = browser_mgr.page
        
        return {
            "success": True,
            "message": "浏览器初始化成功",
            "config": {
                "headless": headless,
                "viewport": f"{viewport_width}x{viewport_height}"
            }
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"初始化失败: {str(e)}",
            "error": str(e)
        }


async def navigate_to(
    url: str,
    wait_until: str = "networkidle",
    wait_for_selector: str = None,
    wait_seconds: int = 0
) -> Dict[str, Any]:
    """
    导航到指定 URL
    
    Args:
        url: 目标网址
        wait_until: 等待策略 ("load", "domcontentloaded", "networkidle")
        wait_for_selector: 等待指定元素出现后再返回（如 ".main-content"）
        wait_seconds: 额外等待秒数（用于动态渲染页面）
    
    Returns:
        导航结果 {"success": bool, "url": str, "title": str}
    """
    try:
        browser = _state.get("browser_manager")
        if browser is None:
            return {"success": False, "message": "浏览器未初始化，请先调用 init_browser"}
        
        page = await browser.navigate(url, wait_until=wait_until)
        
        # 等待指定元素出现
        if wait_for_selector:
            await page.wait_for_selector(wait_for_selector, timeout=30000)
        
        # 额外等待时间（用于动态渲染）
        if wait_seconds > 0:
            await asyncio.sleep(wait_seconds)
        
        return {
            "success": True,
            "message": f"已导航到 {url}",
            "url": page.url,
            "title": await page.title()
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"导航失败: {str(e)}",
            "error": str(e)
        }


async def close_page() -> Dict[str, Any]:
    """关闭当前页面"""
    try:
        browser = _state.get("browser_manager")
        if browser:
            await browser.close_page()
        return {"success": True, "message": "页面已关闭"}
    except Exception as e:
        return {"success": False, "message": str(e)}


async def cleanup() -> Dict[str, Any]:
    """清理所有资源"""
    try:
        await cleanup_browser()
        _state.clear()
        return {"success": True, "message": "资源已清理"}
    except Exception as e:
        return {"success": False, "message": str(e)}


async def take_screenshot(name: str = "screenshot", full_page: bool = False) -> Dict[str, Any]:
    """
    截图
    
    Args:
        name: 文件名
        full_page: 是否截取整页
    
    Returns:
        截图结果 {"success": bool, "path": str}
    """
    try:
        browser = _state.get("browser_manager")
        if browser is None:
            return {"success": False, "message": "浏览器未初始化"}
        
        path = await browser.take_screenshot(name, full_page)
        
        return {
            "success": True,
            "message": f"截图已保存: {path}",
            "path": path
        }
    except Exception as e:
        return {"success": False, "message": str(e)}


async def get_page_info() -> Dict[str, Any]:
    """获取当前页面信息"""
    try:
        browser = _state.get("browser_manager")
        if browser is None:
            return {"success": False, "message": "浏览器未初始化"}
        
        info = await browser.get_page_info()
        return {
            "success": True,
            **info
        }
    except Exception as e:
        return {"success": False, "message": str(e)}


async def wait_for_timeout(seconds: int = 1) -> Dict[str, Any]:
    """
    等待指定时间（用于动态内容加载）
    
    Args:
        seconds: 等待秒数
    
    Returns:
        等待结果
    """
    try:
        browser = _state.get("browser_manager")
        if browser is None or browser.page is None:
            return {"success": False, "message": "浏览器未初始化"}
        
        await browser.page.wait_for_timeout(seconds * 1000)
        
        return {
            "success": True,
            "message": f"已等待 {seconds} 秒"
        }
    except Exception as e:
        return {"success": False, "message": str(e)}


async def scroll_page(
    direction: str = "down",
    amount: int = 1,
    selector: str = None
) -> Dict[str, Any]:
    """
    滚动页面（用于加载更多内容）
    
    Args:
        direction: 滚动方向 ("down", "up")
        amount: 滚动次数
        selector: 可选，滚动到指定元素
    
    Returns:
        滚动结果
    """
    try:
        browser = _state.get("browser_manager")
        if browser is None or browser.page is None:
            return {"success": False, "message": "浏览器未初始化"}
        
        page = browser.page
        
        for i in range(amount):
            if selector:
                await page.locator(selector).scroll_into_view_if_needed()
            else:
                if direction == "down":
                    await page.evaluate("window.scrollBy(0, window.innerHeight)")
                else:
                    await page.evaluate("window.scrollBy(0, -window.innerHeight)")
            
            await page.wait_for_timeout(500)  # 每次滚动后短暂等待
        
        return {
            "success": True,
            "message": f"已向 {direction} 滚动 {amount} 次"
        }
    except Exception as e:
        return {"success": False, "message": str(e)}


async def dismiss_popup(selector: str = "button:has-text('取消'), button:has-text('关闭'), .close, [aria-label='关闭']") -> Dict[str, Any]:
    """
    关闭弹窗/广告
    
    Args:
        selector: 关闭按钮选择器
    
    Returns:
        结果
    """
    try:
        browser = _state.get("browser_manager")
        if browser is None or browser.page is None:
            return {"success": False, "message": "浏览器未初始化"}
        
        page = browser.page
        
        # 尝试多个常见关闭选择器
        selectors = selector.split(", ")
        for sel in selectors:
            try:
                btn = page.locator(sel).first
                if await btn.is_visible(timeout=2000):
                    await btn.click()
                    return {
                        "success": True,
                        "message": f"已关闭弹窗: {sel}"
                    }
            except:
                continue
        
        return {
            "success": False,
            "message": "未找到弹窗关闭按钮"
        }
    except Exception as e:
        return {"success": False, "message": str(e)}


async def wait_for_element(
    selector: str,
    timeout: int = 15000,
    state: str = "visible"
) -> Dict[str, Any]:
    """
    等待指定元素出现
    
    Args:
        selector: 元素选择器
        timeout: 超时时间（毫秒）
        state: 状态 ("visible", "attached", "hidden", "detached")
    
    Returns:
        等待结果
    """
    try:
        browser = _state.get("browser_manager")
        if browser is None or browser.page is None:
            return {"success": False, "message": "浏览器未初始化"}
        
        page = browser.page
        locator = page.locator(selector)
        
        if state == "visible":
            await locator.wait_for(timeout=timeout)
        elif state == "hidden":
            await locator.wait_for(state="hidden", timeout=timeout)
        
        count = await locator.count()
        
        return {
            "success": True,
            "message": f"元素 {selector} 已就绪",
            "count": count
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"等待元素超时: {selector}",
            "error": str(e)
        }


# ============================================================================
# 页面分析工具
# ============================================================================

async def analyze_page() -> Dict[str, Any]:
    """
    分析当前页面结构
    这是核心功能，大模型通过此函数了解页面有哪些可交互元素
    
    Returns:
        分析结果，包含完整的元素地图
    """
    try:
        browser = _state.get("browser_manager")
        if browser is None or browser.page is None:
            return {"success": False, "message": "浏览器未初始化或无活动页面"}
        
        analyzer = PageAnalyzer(browser.page)
        structure = await analyzer.analyze()
        
        # 保存到全局状态
        _state["page_structure"] = structure
        
        # 生成元素地图
        element_map = await analyzer.generate_element_map(structure)
        _state["element_map"] = element_map
        
        # 保存分析报告
        await analyzer.save_analysis(structure, "./analysis_report.json")
        
        return {
            "success": True,
            "message": "页面分析完成",
            "summary": {
                "url": structure.url,
                "title": structure.title,
                "buttons": len(structure.buttons),
                "links": len(structure.links),
                "inputs": len(structure.inputs),
                "forms": len(structure.forms),
                "navigation_items": len(structure.navigation),
                "sections": len(structure.key_sections),
                "total_interactive_elements": len(structure.elements),
            },
            "element_map": element_map,
            "report_file": "./analysis_report.json"
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"分析失败: {str(e)}",
            "error": str(e)
        }


async def get_element_info(selector: str) -> Dict[str, Any]:
    """
    获取指定元素的详细信息
    
    Args:
        selector: CSS 选择器或 XPath
    
    Returns:
        元素信息 {"tag", "text", "attributes", "visible", "enabled", "bbox"}
    """
    try:
        browser = _state.get("browser_manager")
        if browser is None or browser.page is None:
            return {"success": False, "message": "浏览器未初始化"}
        
        locator = browser.page.locator(selector).first
        
        # 获取多种属性
        info = {
            "tag": await locator.evaluate("el => el.tagName"),
            "text": (await locator.inner_text())[:200],
            "html": (await locator.inner_html())[:500],
            "attributes": await locator.evaluate("""el => {
                const attrs = {};
                for (const attr of el.attributes) {
                    attrs[attr.name] = attr.value;
                }
                return attrs;
            }"""),
            "visible": await locator.is_visible(),
            "enabled": not await locator.is_disabled(),
            "bounding_box": await locator.bounding_box(),
        }
        
        return {
            "success": True,
            "selector": selector,
            **info
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"获取元素信息失败: {str(e)}",
            "selector": selector
        }


async def find_elements(pattern: str, search_in: str = "text") -> Dict[str, Any]:
    """
    查找匹配的元素
    
    Args:
        pattern: 搜索模式
        search_in: 搜索范围 ("text", "selector", "role")
    
    Returns:
        匹配的元素列表
    """
    try:
        browser = _state.get("browser_manager")
        if browser is None or browser.page is None:
            return {"success": False, "message": "浏览器未初始化"}
        
        page = browser.page
        
        if search_in == "text":
            # 按文本搜索
            locators = page.get_by_text(pattern, exact=False)
        elif search_in == "role":
            locators = page.get_by_role(pattern)
        else:
            locators = page.locator(pattern)
        
        count = await locators.count()
        elements = []
        
        for i in range(min(count, 20)):  # 限制数量
            try:
                el = locators.nth(i)
                elements.append({
                    "index": i,
                    "text": (await el.inner_text())[:100],
                    "tag": await el.evaluate("el => el.tagName"),
                    "visible": await el.is_visible(),
                    "selector": pattern,
                })
            except Exception:
                continue
        
        return {
            "success": True,
            "pattern": pattern,
            "count": count,
            "elements": elements
        }
    except Exception as e:
        return {"success": False, "message": str(e)}


async def interact_element(
    action: str,
    selector: str,
    value: Optional[str] = None,
    options: Optional[List[str]] = None,
    timeout: int = 10000
) -> Dict[str, Any]:
    """
    与元素交互
    
    Args:
        action: 操作类型 ("click", "fill", "select", "hover", "check", "uncheck")
        selector: 元素选择器
        value: 输入值或选择选项
        options: select 选项列表
        timeout: 超时时间（毫秒）
    
    Returns:
        交互结果
    """
    try:
        browser = _state.get("browser_manager")
        if browser is None or browser.page is None:
            return {"success": False, "message": "浏览器未初始化"}
        
        page = browser.page
        locator = page.locator(selector)
        
        # 等待元素出现
        await locator.wait_for(timeout=timeout)
        
        if action == "click":
            await locator.click(timeout=timeout)
            msg = f"已点击: {selector}"
            
        elif action == "dblclick":
            await locator.dblclick(timeout=timeout)
            msg = f"已双击: {selector}"
            
        elif action == "rightclick":
            await locator.click(button="right", timeout=timeout)
            msg = f"已右键点击: {selector}"
            
        elif action == "fill":
            if value is None:
                return {"success": False, "message": "fill 操作需要提供 value 参数"}
            await locator.fill(value, timeout=timeout)
            msg = f"已输入: {value}"
            
        elif action == "type":
            if value is None:
                return {"success": False, "message": "type 操作需要提供 value 参数"}
            await locator.type_(value, delay=50, timeout=timeout)
            msg = f"已逐字输入: {value}"
            
        elif action == "select":
            if options is None:
                return {"success": False, "message": "select 操作需要提供 options 参数"}
            await locator.select_option(options, timeout=timeout)
            msg = f"已选择: {options}"
            
        elif action == "hover":
            await locator.hover(timeout=timeout)
            msg = f"已悬停: {selector}"
            
        elif action == "check":
            await locator.check(timeout=timeout)
            msg = f"已勾选: {selector}"
            
        elif action == "uncheck":
            await locator.uncheck(timeout=timeout)
            msg = f"已取消勾选: {selector}"
            
        else:
            return {"success": False, "message": f"未知操作: {action}"}
        
        # 操作后截图
        screenshot = await browser.take_screenshot(f"after_{action}")
        
        return {
            "success": True,
            "message": msg,
            "action": action,
            "selector": selector,
            "screenshot": screenshot
        }
        
    except PlaywrightTimeout:
        return {
            "success": False,
            "message": f"操作超时（{timeout}ms），元素可能不可见: {selector}"
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"操作失败: {str(e)}",
            "action": action,
            "selector": selector
        }


# ============================================================================
# 脚本生成工具
# ============================================================================

async def generate_script(task: str, language: str = "python") -> Dict[str, Any]:
    """
    根据当前页面和任务描述生成自动化脚本
    
    Args:
        task: 任务描述，如 "登录并搜索 Python 职位"
        language: 脚本语言（目前仅支持 python）
    
    Returns:
        生成结果 {"success": bool, "script": GeneratedScript, "filepath": str}
    """
    try:
        structure = _state.get("page_structure")
        element_map = _state.get("element_map")
        
        if structure is None and element_map is None:
            # 尝试重新分析
            analysis = await analyze_page()
            if not analysis.get("success"):
                return analysis
        
        generator = ScriptGenerator()
        
        if structure:
            script = generator.generate(structure, task, language)
        else:
            script = generator.generate_with_elements(element_map, task)
        
        # 保存脚本
        filepath = generator.save_script(script)
        _state["generated_scripts"].append(script)
        
        return {
            "success": True,
            "message": f"脚本已生成: {script.filename}",
            "filename": script.filename,
            "filepath": filepath,
            "language": language,
            "description": task,
            "steps": script.steps,
            "preview": script.content[:500] + "..."  # 预览前500字符
        }
        
    except Exception as e:
        return {
            "success": False,
            "message": f"生成脚本失败: {str(e)}",
            "error": str(e)
        }


async def execute_script(filepath: str) -> Dict[str, Any]:
    """
    执行已生成的脚本
    
    Args:
        filepath: 脚本文件路径
    
    Returns:
        执行结果
    """
    try:
        browser = _state.get("browser_manager")
        if browser is None:
            await init_browser()
            browser = _state.get("browser_manager")
        
        executor = ScriptExecutor(browser)
        result = await executor.execute_script_file(filepath)
        
        return {
            "success": result.success,
            "message": result.message,
            "duration": result.duration,
            "error": result.error,
            "screenshot": result.screenshot_path
        }
        
    except Exception as e:
        return {
            "success": False,
            "message": f"执行失败: {str(e)}",
            "error": str(e)
        }


# ============================================================================
# 执行命令工具（给大模型直接调用）
# ============================================================================

async def execute_command(command: Dict[str, Any]) -> Dict[str, Any]:
    """
    执行单个命令（统一接口）
    
    Args:
        command: 命令对象，如 {"action": "click", "selector": "#btn"}
    
    Returns:
        执行结果
    """
    action = command.get("action")
    
    # 路由到对应函数
    if action == "navigate":
        return await navigate_to(command.get("url", ""), command.get("wait_until", "networkidle"))
    
    elif action == "analyze":
        return await analyze_page()
    
    elif action in ["click", "dblclick", "rightclick", "fill", "type", "select", "hover", "check", "uncheck"]:
        return await interact_element(
            action=action,
            selector=command.get("selector", ""),
            value=command.get("value"),
            options=command.get("options"),
            timeout=command.get("timeout", 10000)
        )
    
    elif action == "screenshot":
        return await take_screenshot(
            name=command.get("name", "screenshot"),
            full_page=command.get("full_page", False)
        )
    
    elif action == "get_info":
        return await get_element_info(command.get("selector", ""))
    
    elif action == "find":
        return await find_elements(
            pattern=command.get("pattern", ""),
            search_in=command.get("search_in", "text")
        )
    
    elif action == "wait":
        import asyncio
        await asyncio.sleep(command.get("seconds", 2))
        return {"success": True, "message": f"等待 {command.get('seconds', 2)} 秒"}
    
    elif action == "generate":
        return await generate_script(
            task=command.get("task", ""),
            language=command.get("language", "python")
        )
    
    elif action == "execute":
        return await execute_script(command.get("filepath", ""))
    
    else:
        return {
            "success": False,
            "message": f"未知命令: {action}"
        }


# ============================================================================
# 工具注册表（供 Skill 框架使用）
# ============================================================================

TOOLS = [
    {
        "name": "init_browser",
        "description": "初始化浏览器",
        "parameters": {
            "type": "object",
            "properties": {
                "headless": {"type": "boolean", "description": "是否无头模式"},
                "viewport_width": {"type": "integer", "description": "视口宽度"},
                "viewport_height": {"type": "integer", "description": "视口高度"},
            }
        }
    },
    {
        "name": "navigate_to",
        "description": "打开指定网页",
        "parameters": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "网页URL"},
                "wait_until": {"type": "string", "enum": ["load", "domcontentloaded", "networkidle"]}
            },
            "required": ["url"]
        }
    },
    {
        "name": "analyze_page",
        "description": "分析当前页面结构，提取所有可交互元素",
        "parameters": {"type": "object", "properties": {}}
    },
    {
        "name": "get_element_info",
        "description": "获取指定元素的详细信息",
        "parameters": {
            "type": "object",
            "properties": {
                "selector": {"type": "string", "description": "CSS选择器"}
            },
            "required": ["selector"]
        }
    },
    {
        "name": "find_elements",
        "description": "查找包含特定文本的元素",
        "parameters": {
            "type": "object",
            "properties": {
                "pattern": {"type": "string", "description": "搜索文本"},
                "search_in": {"type": "string", "enum": ["text", "selector", "role"]}
            },
            "required": ["pattern"]
        }
    },
    {
        "name": "interact_element",
        "description": "与页面元素交互（点击、输入等）",
        "parameters": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["click", "fill", "select", "hover", "check"]},
                "selector": {"type": "string"},
                "value": {"type": "string"}
            },
            "required": ["action", "selector"]
        }
    },
    {
        "name": "take_screenshot",
        "description": "截取当前页面",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "full_page": {"type": "boolean"}
            }
        }
    },
    {
        "name": "generate_script",
        "description": "根据任务描述生成自动化脚本",
        "parameters": {
            "type": "object",
            "properties": {
                "task": {"type": "string", "description": "任务描述"},
                "language": {"type": "string"}
            },
            "required": ["task"]
        }
    },
    {
        "name": "execute_command",
        "description": "执行通用命令",
        "parameters": {
            "type": "object",
            "properties": {
                "action": {"type": "string"},
                "params": {"type": "object"}
            }
        }
    },
]
