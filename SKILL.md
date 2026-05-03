---
name: surfer
description: "An MCP Skill that enables AI to autonomously browse the web, perform actions, and extract data"
argument-hint: "[任务描述，如：打开 GitHub 并登录]"
version: "1.0.0"
user-invocable: true
allowed-tools: Read, Write, Edit, Bash, execute_command, init_browser, navigate_to, analyze_page, get_element_info, find_elements, interact_element, take_screenshot, generate_script, cleanup, wait_for_timeout, scroll_page, dismiss_popup, wait_for_element
---

# Surfer

> 让 AI 能够自主浏览网页、执行操作、提取数据的 MCP Skill

## 概述

Surfer 是一个基于 [Model Context Protocol (MCP)](https://modelcontextprotocol.io) 的 Skill，它赋予大语言模型操控浏览器的能力。通过这个 Skill，AI 可以像人类一样浏览网页、点击按钮、填写表单、截图记录。

## 功能特性

| 特性 | 说明 |
|------|------|
| **智能分析** | 自动识别页面可交互元素（按钮、输入框、链接、下拉菜单） |
| **元素交互** | 支持点击、双击、输入、选择、悬停、勾选等操作 |
| **截图取证** | 记录操作过程和结果，便于调试 |
| **脚本生成** | 根据任务自动生成可复用的 Python 脚本 |
| **批量执行** | 支持批量操作和循环任务 |

## 架构图

```
┌─────────────────────────────────────────────────────────────────┐
│                         用户请求                                  │
│                  "帮我登录 GitHub 并搜索仓库"                     │
└─────────────────────────────┬───────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      MCP Client (Claude)                        │
└─────────────────────────────┬───────────────────────────────────┘
                              │ Tool Calls
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                       Surfer Skill                              │
├─────────────────────────────────────────────────────────────────┤
│  init_browser()      →  启动浏览器                                │
│  navigate_to()       →  打开网页                                 │
│  analyze_page()      →  分析页面结构                             │
│  interact_element()  →  执行操作                                 │
│  take_screenshot()   →  截图保存（截图后必须读取）                    │
│  generate_script()   →  生成脚本                                 │
│  cleanup()           →  清理资源                                 │
└─────────────────────────────┬───────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Playwright Browser                           │
│                  (Chromium / Firefox / WebKit)                   │
└─────────────────────────────────────────────────────────────────┘
```

## 工具清单

### 浏览器控制

#### `init_browser`
初始化浏览器会话。

```json
{
  "name": "init_browser",
  "description": "初始化浏览器会话",
  "parameters": {
    "type": "object",
    "properties": {
      "headless": {
        "type": "boolean",
        "description": "是否无头模式运行（默认 false）"
      },
      "viewport_width": {
        "type": "integer",
        "description": "视口宽度（默认 1280）"
      },
      "viewport_height": {
        "type": "integer",
        "description": "视口高度（默认 720）"
      }
    }
  }
}
```

**示例：**
```json
{
  "headless": false,
  "viewport_width": 1280,
  "viewport_height": 720
}
```

#### `navigate_to`
导航到指定网页。

```json
{
  "name": "navigate_to",
  "description": "导航到指定网页",
  "parameters": {
    "type": "object",
    "properties": {
      "url": {
        "type": "string",
        "description": "目标网址",
        "required": true
      },
      "wait_until": {
        "type": "string",
        "description": "等待策略: load | domcontentloaded | networkidle",
        "default": "networkidle"
      }
    },
    "required": ["url"]
  }
}
```

#### `take_screenshot`
截取当前页面。**重要：截图后必须用 Read 工具读取截图文件来查看页面状态！**

```json
{
  "name": "take_screenshot",
  "description": "截取当前页面。重要：截图后必须用 Read 工具读取截图文件来查看页面状态！",
  "parameters": {
    "type": "object",
    "properties": {
      "name": {
        "type": "string",
        "description": "截图文件名（不含扩展名）"
      },
      "full_page": {
        "type": "boolean",
        "description": "是否截取整页（默认 false）"
      }
    }
  }
}
```

**使用示例：**
```python
await take_screenshot(name="logged_in")
# 截图保存到 ./screenshots/logged_in.png
# 截图后必须读取: Read screenshot: ./screenshots/logged_in.png
```

### 页面分析

#### `analyze_page`
分析当前页面结构，提取所有可交互元素。

```json
{
  "name": "analyze_page",
  "description": "分析当前页面结构，提取所有可交互元素",
  "parameters": {
    "type": "object",
    "properties": {}
  }
}
```

**返回示例：**
```json
{
  "success": true,
  "summary": {
    "url": "https://github.com",
    "title": "GitHub",
    "buttons": 15,
    "links": 120,
    "inputs": 2,
    "forms": 1,
    "total_interactive_elements": 45
  },
  "element_map": {
    "interactive_elements_summary": {
      "buttons": 15,
      "links": 120,
      "inputs": 2
    },
    "navigation": {
      "Pull requests": "/pulls",
      "Issues": "/issues"
    },
    "detailed_elements": [
      {
        "selector": "#login_field",
        "tag": "input",
        "text": "",
        "suggested_action": "fill"
      },
      {
        "selector": "text=Sign in",
        "tag": "button",
        "text": "Sign in",
        "suggested_action": "click"
      }
    ]
  }
}
```

#### `get_element_info`
获取指定元素的详细信息。

```json
{
  "name": "get_element_info",
  "description": "获取指定元素的详细信息",
  "parameters": {
    "type": "object",
    "properties": {
      "selector": {
        "type": "string",
        "description": "CSS 选择器或 XPath"
      }
    },
    "required": ["selector"]
  }
}
```

#### `find_elements`
查找包含特定文本的元素。

```json
{
  "name": "find_elements",
  "description": "查找包含特定文本的元素",
  "parameters": {
    "type": "object",
    "properties": {
      "pattern": {
        "type": "string",
        "description": "搜索文本"
      },
      "search_in": {
        "type": "string",
        "description": "搜索范围: text | selector | role"
      }
    },
    "required": ["pattern"]
  }
}
```

### 元素交互

#### `interact_element`
与页面元素交互。

```json
{
  "name": "interact_element",
  "description": "与页面元素交互（点击、输入等）",
  "parameters": {
    "type": "object",
    "properties": {
      "action": {
        "type": "string",
        "enum": ["click", "dblclick", "rightclick", "fill", "type", "select", "hover", "check", "uncheck"],
        "description": "操作类型"
      },
      "selector": {
        "type": "string",
        "description": "元素选择器"
      },
      "value": {
        "type": "string",
        "description": "输入值（fill/type 时需要）"
      },
      "timeout": {
        "type": "integer",
        "description": "超时时间（毫秒）"
      }
    },
    "required": ["action", "selector"]
  }
}
```

**支持的 action：**

| action | 说明 | 示例 |
|--------|------|------|
| `click` | 单击 | `{"action": "click", "selector": "#submit"}` |
| `dblclick` | 双击 | `{"action": "dblclick", "selector": ".item"}` |
| `rightclick` | 右键 | `{"action": "rightclick", "selector": ".item"}` |
| `fill` | 填充文本 | `{"action": "fill", "selector": "#input", "value": "hello"}` |
| `type` | 逐字输入 | `{"action": "type", "selector": "#input", "value": "hello"}` |
| `select` | 下拉选择 | `{"action": "select", "selector": "select", "options": ["A", "B"]}` |
| `hover` | 悬停 | `{"action": "hover", "selector": ".menu"}` |
| `check` | 勾选 | `{"action": "check", "selector": "#agree"}` |
| `uncheck` | 取消勾选 | `{"action": "uncheck", "selector": "#agree"}` |

### 脚本生成

#### `generate_script`
根据当前页面和任务描述生成自动化脚本。

```json
{
  "name": "generate_script",
  "description": "根据任务描述生成自动化脚本",
  "parameters": {
    "type": "object",
    "properties": {
      "task": {
        "type": "string",
        "description": "任务描述",
        "required": true
      },
      "language": {
        "type": "string",
        "description": "脚本语言（默认 python）"
      }
    },
    "required": ["task"]
  }
}
```

### 辅助工具

#### `cleanup`
清理所有资源。

```json
{
  "name": "cleanup",
  "description": "清理浏览器资源",
  "parameters": {
    "type": "object",
    "properties": {}
  }
}
```

#### `wait_for_timeout`
等待指定时间（用于动态内容加载）。

```json
{
  "name": "wait_for_timeout",
  "description": "等待指定时间（用于动态内容加载）",
  "parameters": {
    "type": "object",
    "properties": {
      "seconds": {
        "type": "integer",
        "description": "等待秒数"
      }
    }
  }
}
```

#### `scroll_page`
滚动页面（用于加载更多内容）。

```json
{
  "name": "scroll_page",
  "description": "滚动页面（用于加载更多内容）",
  "parameters": {
    "type": "object",
    "properties": {
      "direction": {
        "type": "string",
        "description": "滚动方向: down | up"
      },
      "amount": {
        "type": "integer",
        "description": "滚动次数"
      },
      "selector": {
        "type": "string",
        "description": "滚动到指定元素"
      }
    }
  }
}
```

#### `dismiss_popup`
关闭弹窗/广告。

```json
{
  "name": "dismiss_popup",
  "description": "关闭弹窗/广告",
  "parameters": {
    "type": "object",
    "properties": {
      "selector": {
        "type": "string",
        "description": "关闭按钮选择器"
      }
    }
  }
}
```

#### `wait_for_element`
等待指定元素出现。

```json
{
  "name": "wait_for_element",
  "description": "等待指定元素出现",
  "parameters": {
    "type": "object",
    "properties": {
      "selector": {
        "type": "string",
        "description": "元素选择器"
      },
      "timeout": {
        "type": "integer",
        "description": "超时时间（毫秒）"
      },
      "state": {
        "type": "string",
        "description": "状态: visible | hidden"
      }
    },
    "required": ["selector"]
  }
}
```

## 使用示例

### 场景 1：登录 GitHub

```
用户: 帮我打开 GitHub 登录页面并登录
```

**AI 执行步骤：**

```python
# 1. 初始化浏览器
await init_browser(headless=False)

# 2. 打开登录页
await navigate_to(url="https://github.com/login")

# 3. 分析页面结构
analysis = await analyze_page()
# AI 从 element_map 中得知:
# - 用户名输入框: #login_field
# - 密码输入框: #password
# - 登录按钮: input[type='submit']

# 4. 填写表单
await interact_element(action="fill", selector="#login_field", value="user@email.com")
await interact_element(action="fill", selector="#password", value="password")

# 5. 点击登录
await interact_element(action="click", selector="input[type='submit']")

# 6. 截图记录
await take_screenshot(name="logged_in")
# 截图后必须读取: Read screenshot: ./screenshots/logged_in.png
```

### 场景 2：批量数据提取

```
用户: 帮我提取 GitHub 热门仓库的 stars 和 description
```

**AI 执行：**

```python
await init_browser()
await navigate_to(url="https://github.com/search?q=stars:>1000&s=stars&type=repositories")
await analyze_page()

# AI 分析出仓库列表结构后，生成提取脚本
script = await generate_script(
    task="提取前 10 个仓库的名称、star 数和描述"
)
```

### 场景 3：自动化测试

```python
await init_browser()
await navigate_to(url="https://example.com/form")

# 填写表单
await interact_element("fill", "#name", "张三")
await interact_element("fill", "#email", "zhangsan@example.com")
await interact_element("select", "#country", options=["CN"])
await interact_element("check", "#agree")

# 提交
await take_screenshot(name="before_submit")
# 截图后必须读取: Read screenshot: ./screenshots/before_submit.png
await interact_element("click", "button[type='submit']")

# 验证结果
await analyze_page()
await take_screenshot(name="after_submit")
# 截图后必须读取: Read screenshot: ./screenshots/after_submit.png
```

## 最佳实践

### 1. 始终先分析页面

```python
# 推荐
analysis = await analyze_page()
# 根据返回的 element_map 选择合适的 selector

# 不推荐
await interact_element("click", selector=".btn-primary")
```

### 2. 使用精确选择器

```python
# 好的选择器
selector = "#login_field"           # ID 唯一
selector = "button[type='submit']"  # 属性明确
selector = "text=Sign in"           # 文本匹配

# 模糊的选择器
selector = "button"     # 太宽泛
selector = ".btn"       # 可能匹配多个
```

### 3. 添加适当的等待

```python
# 设置超时
await interact_element(
    action="click",
    selector="#submit",
    timeout=10000  # 10 秒超时
)
```

### 4. 关键步骤截图

```python
await take_screenshot(name="step1_initial")
# 截图后必须读取: Read screenshot: ./screenshots/step1_initial.png
# 执行操作...
await take_screenshot(name="step2_after_action")
# 截图后必须读取: Read screenshot: ./screenshots/step2_after_action.png
```

### 5. 检查返回值

```python
result = await interact_element(action="click", selector="#submit")
if not result["success"]:
    await take_screenshot(name="error_state")
    # 截图后必须读取: Read screenshot: ./screenshots/error_state.png
    await analyze_page()  # 重新分析页面
```

## 局限性

| 限制 | 说明 |
|------|------|
| 验证码 | 无法自动处理滑块验证码、图像验证码 |
| 复杂动画 | 依赖动态加载的内容需要额外等待 |
| 多标签页 | 需要显式管理标签页切换 |
| 文件上传 | 需要额外的文件路径配置 |
| 支付流程 | 无法处理第三方支付 |

## 技术栈

- **浏览器引擎**: [Playwright](https://playwright.dev)
- **HTML 解析**: BeautifulSoup + lxml
- **协议**: Model Context Protocol (MCP)
- **Python 版本**: 3.8+

## 安装

```bash
# 安装依赖
pip install playwright
playwright install chromium

# 安装本项目
pip install -e .
```

## License

MIT License

---

# English Summary

## Overview

Surfer is a skill built on the [Model Context Protocol (MCP)](https://modelcontextprotocol.io) that gives large language models the ability to control browsers. AI can browse web pages, click buttons, fill forms, and take screenshots like a human.

## Features

- Smart page analysis — auto-identify interactive elements
- Multi-action support — click, double-click, input, select, hover, check
- Precise selectors — AI-friendly element locating
- Screenshot取证 — record operation process for debugging
- Script generation — auto-generate reusable Python scripts
- Batch execution — support loop tasks and batch operations

## Tool Reference

| Tool | Description |
|------|-------------|
| `init_browser` | Initialize browser session |
| `navigate_to` | Navigate to a specified URL |
| `analyze_page` | Analyze page structure, extract interactive elements |
| `get_element_info` | Get detailed element information |
| `find_elements` | Find elements by text pattern |
| `interact_element` | Interact with elements (click/fill/type/select/hover...) |
| `take_screenshot` | Take current page screenshot |
| `generate_script` | Generate automation script from task |
| `cleanup` | Cleanup browser resources |

## Install

```bash
pip install playwright
playwright install chromium
pip install -e .
```
