#!/usr/bin/env python3
"""
Surfer MCP Server - 为 CodeBuddy 提供浏览器自动化工具
"""

import asyncio
import json
import sys
from pathlib import Path

# 添加 surfer_skill 到路径
sys.path.insert(0, str(Path(__file__).parent))

from surfer_skill.tools import (
    init_browser,
    navigate_to,
    analyze_page,
    get_element_info,
    find_elements,
    interact_element,
    take_screenshot,
    cleanup,
    generate_script,
    wait_for_timeout,
    scroll_page,
    dismiss_popup,
    wait_for_element,
)


TOOLS = {
    "init_browser": init_browser,
    "navigate_to": navigate_to,
    "analyze_page": analyze_page,
    "get_element_info": get_element_info,
    "find_elements": find_elements,
    "interact_element": interact_element,
    "take_screenshot": take_screenshot,
    "cleanup": cleanup,
    "generate_script": generate_script,
    "wait_for_timeout": wait_for_timeout,
    "scroll_page": scroll_page,
    "dismiss_popup": dismiss_popup,
    "wait_for_element": wait_for_element,
}


async def handle_tool(name: str, arguments: dict) -> dict:
    """处理工具调用"""
    if name not in TOOLS:
        return {"error": f"Unknown tool: {name}"}
    
    handler = TOOLS[name]
    try:
        if arguments:
            return await handler(**arguments)
        else:
            return await handler()
    except Exception as e:
        return {"error": str(e)}


async def main():
    """MCP 服务器主循环"""
    while True:
        try:
            line = input()
            if not line:
                continue
            
            request = json.loads(line)
            
            if request.get("method") == "initialize":
                # 返回工具列表
                response = {
                    "jsonrpc": "2.0",
                    "id": request.get("id"),
                    "result": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {},
                        "serverInfo": {
                            "name": "surfer-skill",
                            "version": "1.0.0"
                        }
                    }
                }
                print(json.dumps(response), flush=True)
            
            elif request.get("method") == "tools/list":
                # 返回可用工具
                tools = [
                    {
                        "name": "init_browser",
                        "description": "初始化浏览器会话",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "headless": {"type": "boolean"},
                                "viewport_width": {"type": "integer"},
                                "viewport_height": {"type": "integer"}
                            }
                        }
                    },
                    {
                        "name": "navigate_to",
                        "description": "导航到指定网页（支持动态渲染）",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "url": {"type": "string", "description": "目标网址"},
                                "wait_until": {"type": "string", "description": "等待策略: load|domcontentloaded|networkidle"},
                                "wait_for_selector": {"type": "string", "description": "等待指定元素出现（如 .content）"},
                                "wait_seconds": {"type": "integer", "description": "额外等待秒数（用于动态页面）"}
                            },
                            "required": ["url"]
                        }
                    },
                    {
                        "name": "analyze_page",
                        "description": "分析当前页面结构",
                        "inputSchema": {"type": "object", "properties": {}}
                    },
                    {
                        "name": "interact_element",
                        "description": "与页面元素交互",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "action": {"type": "string"},
                                "selector": {"type": "string"},
                                "value": {"type": "string"}
                            },
                            "required": ["action", "selector"]
                        }
                    },
                    {
                        "name": "take_screenshot",
                        "description": "截取当前页面",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "name": {"type": "string"},
                                "full_page": {"type": "boolean"}
                            }
                        }
                    },
                    {
                        "name": "cleanup",
                        "description": "清理浏览器资源",
                        "inputSchema": {"type": "object", "properties": {}}
                    },
                    {
                        "name": "wait_for_timeout",
                        "description": "等待指定时间（用于动态内容加载）",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "seconds": {"type": "integer", "description": "等待秒数"}
                            }
                        }
                    },
                    {
                        "name": "scroll_page",
                        "description": "滚动页面（用于加载更多内容）",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "direction": {"type": "string", "description": "滚动方向: down|up"},
                                "amount": {"type": "integer", "description": "滚动次数"},
                                "selector": {"type": "string", "description": "滚动到指定元素"}
                            }
                        }
                    },
                    {
                        "name": "dismiss_popup",
                        "description": "关闭弹窗/广告",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "selector": {"type": "string", "description": "关闭按钮选择器"}
                            }
                        }
                    },
                    {
                        "name": "wait_for_element",
                        "description": "等待指定元素出现",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "selector": {"type": "string", "description": "元素选择器"},
                                "timeout": {"type": "integer", "description": "超时时间（毫秒）"},
                                "state": {"type": "string", "description": "状态: visible|hidden"}
                            },
                            "required": ["selector"]
                        }
                    }
                ]
                response = {
                    "jsonrpc": "2.0",
                    "id": request.get("id"),
                    "result": {"tools": tools}
                }
                print(json.dumps(response), flush=True)
            
            elif request.get("method") == "tools/call":
                # 执行工具
                tool_name = request["params"]["name"]
                tool_args = request["params"].get("arguments", {})
                
                result = await handle_tool(tool_name, tool_args)
                
                response = {
                    "jsonrpc": "2.0",
                    "id": request.get("id"),
                    "result": {
                        "content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}]
                    }
                }
                print(json.dumps(response), flush=True)
                
        except EOFError:
            break
        except Exception as e:
            error_response = {
                "jsonrpc": "2.0",
                "id": request.get("id") if 'request' in locals() else None,
                "error": {"code": -32603, "message": str(e)}
            }
            print(json.dumps(error_response), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
