"""
脚本生成器模块
根据页面分析和任务描述生成自动化脚本
"""
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
from pathlib import Path


@dataclass
class GeneratedScript:
    """生成的脚本"""
    filename: str
    language: str
    content: str
    steps: List[Dict[str, Any]]
    description: str


class ScriptGenerator:
    """脚本生成器"""
    
    def __init__(self, output_dir: str = "./generated_scripts"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def generate(self, page_structure, task: str, language: str = "python") -> GeneratedScript:
        """
        根据页面结构和任务生成脚本
        
        Args:
            page_structure: PageAnalyzer 返回的页面结构
            task: 任务描述
            language: 目标语言
        
        Returns:
            GeneratedScript 对象
        """
        if language == "python":
            return self._generate_python(page_structure, task)
        else:
            raise ValueError(f"不支持的语言: {language}")
    
    def generate_with_elements(self, element_map: Dict, task: str) -> GeneratedScript:
        """根据元素地图生成脚本"""
        return self._generate_python_from_map(element_map, task)
    
    def _generate_python(self, structure, task: str) -> GeneratedScript:
        """生成 Python 脚本"""
        steps = []
        code_lines = [
            '"""',
            f"自动化脚本: {task}",
            '自动生成',
            '"""',
            "",
            "from playwright.async_api import async_playwright",
            "",
            "",
            "async def run_automation():",
            "    async with async_playwright() as p:",
            f'        browser = await p.chromium.launch(headless=False)',
            "        page = await browser.new_page()",
            "",
        ]
        
        # 添加导航
        if structure.url:
            code_lines.append(f'        await page.goto("{structure.url}")')
            code_lines.append('        await page.wait_for_load_state("networkidle")')
            code_lines.append("")
        
        # 添加元素操作
        for i, element in enumerate(structure.elements[:5]):
            if element.is_interactive:
                action = element.suggested_action
                selector = element.selector.replace('"', '\\"')
                
                if action == "click":
                    code_lines.append(f'        # 点击: {element.text[:30]}')
                    code_lines.append(f'        await page.locator("{selector}").click()')
                    steps.append({"action": "click", "selector": selector, "element": element.text[:50]})
                elif action == "fill":
                    code_lines.append(f'        # 输入: {element.text[:30]}')
                    code_lines.append(f'        await page.locator("{selector}").fill("")  # TODO: 填入值')
                    steps.append({"action": "fill", "selector": selector})
                code_lines.append("")
        
        # 添加截图
        code_lines.append('        await page.screenshot(path="result.png")')
        code_lines.append("        await browser.close()")
        code_lines.append("")
        code_lines.append("")
        code_lines.append("if __name__ == '__main__':")
        code_lines.append("    import asyncio")
        code_lines.append("    asyncio.run(run_automation())")
        
        filename = f"automation_{len(list(self.output_dir.glob('*.py'))) + 1}.py"
        
        return GeneratedScript(
            filename=filename,
            language="python",
            content="\n".join(code_lines),
            steps=steps,
            description=task
        )
    
    def _generate_python_from_map(self, element_map: Dict, task: str) -> GeneratedScript:
        """根据元素地图生成脚本"""
        code_lines = [
            '"""',
            f"自动化脚本: {task}",
            '自动生成',
            '"""',
            "",
            "from playwright.async_api import async_playwright",
            "",
            "",
            "async def run_automation():",
            "    async with async_playwright() as p:",
            "        browser = await p.chromium.launch(headless=False)",
            "        page = await browser.new_page()",
            "        # TODO: 添加具体操作步骤",
            "        await browser.close()",
            "",
            "",
            "if __name__ == '__main__':",
            "    import asyncio",
            "    asyncio.run(run_automation())",
        ]
        
        filename = f"automation_{len(list(self.output_dir.glob('*.py'))) + 1}.py"
        
        return GeneratedScript(
            filename=filename,
            language="python",
            content="\n".join(code_lines),
            steps=[],
            description=task
        )
    
    def save_script(self, script: GeneratedScript) -> str:
        """保存脚本到文件"""
        filepath = self.output_dir / script.filename
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(script.content)
        return str(filepath)
