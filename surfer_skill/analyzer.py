"""
网页分析器模块
负责：分析网页结构、提取可交互元素、生成元素地图
"""
import asyncio
import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set
from pathlib import Path
from bs4 import BeautifulSoup

from playwright.async_api import Page, Locator

from .config import config


@dataclass
class ElementInfo:
    """元素信息"""
    selector: str                    # 建议的选择器
    selector_type: str               # selector / xpath / text / role
    tag: str                          # HTML 标签
    text: str                         # 显示文本
    attributes: Dict[str, str]       # 关键属性
    role: str                         # ARIA 角色
    is_visible: bool                 # 是否可见
    is_interactive: bool             # 是否可交互
    bbox: Dict[str, float]           # 边界框
    parent_info: str                  # 父元素信息
    suggested_action: str            # 建议的操作类型
    
    def to_dict(self) -> Dict:
        return {
            "selector": self.selector,
            "selector_type": self.selector_type,
            "tag": self.tag,
            "text": self.text[:100] if self.text else "",
            "attributes": self.attributes,
            "role": self.role,
            "is_visible": self.is_visible,
            "is_interactive": self.is_interactive,
            "bbox": self.bbox,
            "parent_info": self.parent_info,
            "suggested_action": self.suggested_action,
        }


@dataclass
class PageStructure:
    """页面结构"""
    url: str
    title: str
    forms: List[Dict]                 # 表单信息
    links: List[Dict]                # 链接信息
    buttons: List[Dict]               # 按钮信息
    inputs: List[Dict]                # 输入框信息
    navigation: Dict[str, str]       # 导航菜单
    key_sections: List[Dict]         # 关键区域
    elements: List[ElementInfo]      # 所有可交互元素


class PageAnalyzer:
    """
    页面分析器
    分析网页结构，提取可交互元素，生成详细的元素地图
    """
    
    def __init__(self, page: Page, config_obj=None):
        self.page = page
        self.config = config_obj or config.analyzer
        self._element_counter = 0
    
    async def analyze(self) -> PageStructure:
        """
        完整分析页面结构
        
        Returns:
            PageStructure 对象
        """
        # 获取基本信息
        url = self.page.url
        title = await self.page.title()
        
        # 分析各类元素
        forms = await self._analyze_forms()
        links = await self._analyze_links()
        buttons = await self._analyze_buttons()
        inputs = await self._analyze_inputs()
        navigation = await self._analyze_navigation()
        key_sections = await self._analyze_sections()
        
        # 提取所有可交互元素
        elements = await self._extract_interactive_elements()
        
        return PageStructure(
            url=url,
            title=title,
            forms=forms,
            links=links,
            buttons=buttons,
            inputs=inputs,
            navigation=navigation,
            key_sections=key_sections,
            elements=elements,
        )
    
    async def _analyze_forms(self) -> List[Dict]:
        """分析表单"""
        forms = []
        
        form_elements = await self.page.query_selector_all("form")
        for form in form_elements:
            form_info = {
                "id": await form.get_attribute("id") or "",
                "action": await form.get_attribute("action") or "",
                "method": await form.get_attribute("method") or "get",
                "inputs": [],
            }
            
            # 获取表单内的输入框
            inputs = await form.query_selector_all("input, textarea, select")
            for inp in inputs:
                inp_info = {
                    "name": await inp.get_attribute("name") or "",
                    "type": await inp.get_attribute("type") or "text",
                    "placeholder": await inp.get_attribute("placeholder") or "",
                    "required": await inp.getattribute("required") is not None,
                }
                form_info["inputs"].append(inp_info)
            
            forms.append(form_info)
        
        return forms
    
    async def _analyze_links(self) -> List[Dict]:
        """分析链接"""
        links = []
        link_elements = await self.page.query_selector_all("a[href]")
        
        for link in link_elements[:50]:  # 限制数量
            try:
                href = await link.get_attribute("href")
                text = (await link.inner_text())[:50].strip()
                visible = await link.is_visible()
                
                if visible and href:
                    links.append({
                        "href": href,
                        "text": text,
                        "selector": await self._get_best_selector(link),
                    })
            except Exception:
                continue
        
        return links
    
    async def _analyze_buttons(self) -> List[Dict]:
        """分析按钮"""
        buttons = []
        
        # 查找所有按钮元素
        button_selectors = [
            "button",
            "[role='button']",
            "input[type='submit']",
            "input[type='button']",
            "input[type='reset']",
            ".btn",
            ".button",
            "[onclick]",
        ]
        
        button_elements = []
        for sel in button_selectors:
            elements = await self.page.query_selector_all(sel)
            button_elements.extend(elements)
        
        for btn in button_elements[:30]:
            try:
                text = (await btn.inner_text())[:50].strip()
                visible = await btn.is_visible()
                disabled = await btn.is_disabled()
                
                if visible:
                    buttons.append({
                        "text": text,
                        "selector": await self._get_best_selector(btn),
                        "disabled": disabled,
                    })
            except Exception:
                continue
        
        return buttons
    
    async def _analyze_inputs(self) -> List[Dict]:
        """分析输入框"""
        inputs = []
        
        input_elements = await self.page.query_selector_all(
            "input:not([type='hidden']), textarea, select"
        )
        
        for inp in input_elements[:30]:
            try:
                visible = await inp.is_visible()
                if not visible:
                    continue
                
                info = {
                    "type": await inp.get_attribute("type") or "text",
                    "name": await inp.get_attribute("name") or "",
                    "id": await inp.get_attribute("id") or "",
                    "placeholder": await inp.get_attribute("placeholder") or "",
                    "label": await self._get_input_label(inp),
                    "selector": await self._get_best_selector(inp),
                }
                inputs.append(info)
            except Exception:
                continue
        
        return inputs
    
    async def _analyze_navigation(self) -> Dict[str, str]:
        """分析导航菜单"""
        nav = {}
        
        nav_elements = await self.page.query_selector_all("nav, .nav, .menu, header")
        
        for nav_el in nav_elements[:3]:
            links = await nav_el.query_selector_all("a")
            for link in links[:10]:
                try:
                    text = (await link.inner_text())[:30].strip()
                    href = await link.get_attribute("href")
                    if text and href:
                        nav[text] = href
                except Exception:
                    continue
        
        return nav
    
    async def _analyze_sections(self) -> List[Dict]:
        """分析页面关键区域"""
        sections = []
        
        section_selectors = [
            ("header", "头部"),
            ("main", "主体"),
            ("footer", "底部"),
            ("aside", "侧边栏"),
            ("#sidebar", "侧边"),
            (".sidebar", "侧边"),
            (".content", "内容区"),
            ("#content", "内容区"),
            (".main", "主内容"),
        ]
        
        for selector, name in section_selectors:
            elements = await self.page.query_selector_all(selector)
            if elements:
                for el in elements[:1]:
                    try:
                        visible = await el.is_visible()
                        if visible:
                            sections.append({
                                "name": name,
                                "selector": selector,
                                "text_preview": (await el.inner_text())[:100].strip(),
                            })
                    except Exception:
                        continue
        
        return sections
    
    async def _extract_interactive_elements(self) -> List[ElementInfo]:
        """提取所有可交互元素"""
        elements = []
        
        # 获取页面 HTML
        html = await self.page.content()
        soup = BeautifulSoup(html, "html.parser")
        
        # 交互性标签
        interactive_tags = ["a", "button", "input", "textarea", "select"]
        
        for tag in interactive_tags:
            tag_elements = soup.find_all(tag)
            for el in tag_elements[:self.config.max_elements]:
                try:
                    # 转换回 Playwright locator
                    selector = self._get_soup_selector(tag, el)
                    
                    try:
                        locator = self.page.locator(selector).first
                        visible = await locator.is_visible()
                        
                        if not visible:
                            continue
                        
                        bbox = await locator.bounding_box() or {}
                        
                        info = ElementInfo(
                            selector=selector,
                            selector_type="css",
                            tag=tag,
                            text=el.get_text()[:100].strip() if el.get_text() else "",
                            attributes={k: v for k, v in el.attrs.items() 
                                       if k in ["id", "class", "name", "type", "placeholder", "role"]},
                            role=el.get("role", ""),
                            is_visible=visible,
                            is_interactive=tag in ["a", "button"] or el.has_attr("onclick"),
                            bbox=bbox,
                            parent_info=self._get_parent_info(el),
                            suggested_action=self._suggest_action(tag, el),
                        )
                        elements.append(info)
                        
                    except Exception:
                        continue
                        
                except Exception:
                    continue
        
        return elements
    
    def _get_soup_selector(self, tag: str, el) -> str:
        """为 BeautifulSoup 元素生成选择器"""
        # 优先使用 ID
        if el.get("id"):
            return f"#{el['id']}"
        
        # 使用类名
        classes = el.get("class", [])
        if classes:
            class_selector = ".".join(classes[:2])  # 只取前两个类
            return f"{tag}.{class_selector}"
        
        # 使用 name 属性
        if el.get("name"):
            return f"{tag}[name='{el['name']}']"
        
        return tag
    
    async def _get_best_selector(self, locator: Locator) -> str:
        """获取最佳选择器"""
        try:
            # 尝试获取 data-testid
            test_id = await locator.get_attribute("data-testid")
            if test_id:
                return f"[data-testid='{test_id}']"
            
            # 尝试获取 id
            el_id = await locator.get_attribute("id")
            if el_id:
                # 确认 id 唯一
                count = await self.page.locator(f"#{el_id}").count()
                if count == 1:
                    return f"#{el_id}"
            
            # 尝试获取 data-* 属性
            for attr in ["data-id", "data-key", "data-value"]:
                val = await locator.get_attribute(attr)
                if val:
                    return f"[{attr}='{val}']"
            
            # 使用文本内容
            text = (await locator.inner_text()).strip()[:30]
            if text and len(text) > 2:
                # 转义引号
                escaped = text.replace("'", "\\'")
                count = await self.page.locator(f"text={escaped}").count()
                if count <= 3:
                    return f"text={escaped}"
            
            # 回退到标签 + 类
            tag = (await locator.evaluate("el => el.tagName")).lower()
            classes = (await locator.get_attribute("class") or "").split()[:2]
            if classes:
                return f"{tag}.{' '.join(classes)}"
            
            return tag
            
        except Exception:
            return "body"
    
    async def _get_input_label(self, locator: Locator) -> str:
        """获取输入框的标签"""
        try:
            # 查找关联的 label
            input_id = await locator.get_attribute("id")
            if input_id:
                label = await self.page.locator(f"label[for='{input_id}']").first
                if await label.count() > 0:
                    return await label.inner_text()
            
            # 查找父级 label
            parent = await locator.locator("xpath=ancestor::label").first
            if await parent.count() > 0:
                return await parent.inner_text()
            
            # 查找前面的兄弟元素
            prev = await locator.locator("xpath=preceding-sibling::*[1]").first
            if await prev.count() > 0:
                prev_text = await prev.inner_text()
                if prev_text:
                    return prev_text
                    
        except Exception:
            pass
        
        return await locator.get_attribute("placeholder") or ""
    
    def _get_parent_info(self, el) -> str:
        """获取父元素信息"""
        parent = el.parent
        if parent:
            parent_tag = parent.name
            parent_id = parent.get("id", "")
            parent_class = " ".join(parent.get("class", [])[:2])
            return f"{parent_tag}#{parent_id}.{parent_class}" if parent_id or parent_class else parent_tag
        return ""
    
    def _suggest_action(self, tag: str, el) -> str:
        """建议操作类型"""
        if tag == "a":
            return "click"  # 点击跳转
        elif tag == "button":
            return "click"
        elif tag == "input":
            input_type = el.get("type", "text").lower()
            if input_type in ["submit", "button"]:
                return "click"
            return "fill"  # 输入
        elif tag == "textarea":
            return "fill"
        elif tag == "select":
            return "select"
        return "click"
    
    async def generate_element_map(self, structure: PageStructure) -> Dict:
        """生成元素地图（供大模型理解）"""
        return {
            "page": {
                "url": structure.url,
                "title": structure.title,
            },
            "interactive_elements_summary": {
                "buttons": len(structure.buttons),
                "links": len(structure.links),
                "inputs": len(structure.inputs),
                "forms": len(structure.forms),
            },
            "navigation": structure.navigation,
            "key_sections": structure.key_sections,
            "detailed_elements": [e.to_dict() for e in structure.elements[:20]],  # 限制数量
        }
    
    async def save_analysis(self, structure: PageStructure, filepath: str):
        """保存分析结果"""
        report = {
            "page": {
                "url": structure.url,
                "title": structure.title,
            },
            "forms": structure.forms,
            "links": structure.links[:20],
            "buttons": structure.buttons,
            "inputs": structure.inputs,
            "navigation": structure.navigation,
            "sections": structure.key_sections,
            "elements": [e.to_dict() for e in structure.elements],
        }
        
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        return filepath
