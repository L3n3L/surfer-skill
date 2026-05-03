# 冲浪者 (Surfer)

> 让 AI 能够自主浏览网页、执行操作、提取数据的 MCP Skill

[![GitHub Stars](https://img.shields.io/github/stars/L3n3L/surfer-skill?style=social)](https://github.com/L3n3L/surfer-skill)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](https://github.com/L3n3L/surfer-skill/pulls)
[![Python 3.8+](https://img.shields.io/badge/Python-3.8+-3776AB?logo=python&logoColor=white)](https://python.org)
[![Playwright](https://img.shields.io/badge/Playwright-45baee?logo=playwright&logoColor=white)](https://playwright.dev)
[![MCP](https://img.shields.io/badge/MCP-Skill-ff6b6b)](https://modelcontextprotocol.io)

---

你的 AI Agent 很强大，但它**无法自主浏览网页**。

你没法简单告诉 AI "帮我登录 GitHub 并搜索仓库" —— AI 不知道有哪些按钮可以点，不知道输入框的选择器是什么，更无法处理那些需要浏览器操作的复杂场景。

**Surfer** 解决了这个问题。

一句话：告诉 AI 你想做什么，它自己完成。

---

## 目录

功能特性 · 安装 · 快速开始 · 使用示例 · API 参考 · 项目结构 · English

---

## 功能特性

| 功能 | 说明 |
|------|------|
| **智能页面分析** | 自动识别可交互元素（按钮、输入框、链接、下拉菜单） |
| **多操作支持** | 点击、双击、右键、输入、选择、悬停、勾选 |
| **精确选择器** | 提供 AI 友好的元素定位信息 |
| **截图取证** | 记录操作过程和结果，便于调试 |
| **脚本生成** | 根据任务自动生成可复用的 Python 脚本 |
| **批量执行** | 支持循环任务和批量操作 |
| **动态渲染支持** | 处理 Vue/React 等 SPA 页面的动态加载 |
| **弹窗处理** | 自动关闭弹窗和广告 |

---

## 安装

### 方式一：pip 安装

```bash
# 安装依赖
pip install playwright
playwright install chromium

# 安装本项目
pip install -e .
```

### 方式二：作为 AI Agent Skill

```bash
# Claude Code
npx skills add L3n3L/surfer-skill

# 或手动安装
git clone https://github.com/L3n3L/surfer-skill.git
cp -r surfer-skill/skills/surfer ~/.claude/skills/
```

---

## 快速开始

### 自然语言交互

安装 skill 后，直接用自然语言告诉 AI：

```
你: "帮我打开 GitHub 登录页面"
你: "登录 GitHub，用户名是 xxx，密码是 xxx"
你: "提取页面上所有文章的标题和链接"
你: "滚动加载更多内容，然后提取所有商品信息"
```

AI 读取 `SKILL.md` 后知道如何执行每一步操作。

### Python API

```python
import asyncio
from surfer_skill import init_browser, navigate_to, analyze_page, interact_element

async def main():
    # 初始化浏览器
    await init_browser(headless=False)
    
    # 打开网页
    await navigate_to(url="https://github.com")
    
    # 分析页面
    analysis = await analyze_page()
    print(analysis["element_map"])
    
    # 执行操作
    await interact_element(action="click", selector="a[href='/login']")

asyncio.run(main())
```

---

## 使用示例

### 场景一：登录 GitHub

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
```

### 场景二：批量数据提取

```
用户: 帮我提取 GitHub 热门仓库的 stars 和 description
```

```python
await init_browser()
await navigate_to(url="https://github.com/search?q=stars:>1000&s=stars&type=repositories")
await analyze_page()

# AI 分析出仓库列表结构后，生成提取脚本
script = await generate_script(
    task="提取前 10 个仓库的名称、star 数和描述"
)
```

### 场景三：处理动态渲染页面

有些页面（如 Vue/React 应用）需要等待内容加载才能操作：

```python
# 等待内容加载
await navigate_to(
    url="https://example.com/dashboard",
    wait_for_selector=".main-content",
    wait_seconds=2
)

# 或等待指定元素
await wait_for_element(selector=".data-loaded", timeout=15000)

# 处理可能的弹窗
await dismiss_popup()
```

### 场景四：滚动加载更多内容

社交媒体、电商列表等页面需要滚动才能加载更多：

```python
await init_browser()
await navigate_to(url="https://twitter.com/explore")

# 向下滚动 3 次，每次加载新内容
await scroll_page(direction="down", amount=3)

# 滚动到指定元素
await scroll_page(selector=".load-more-button")

# 分析加载后的内容
await analyze_page()
```

### 场景五：自动化测试

```python
await init_browser()
await navigate_to(url="https://example.com/form")

# 填写表单
await interact_element("fill", "#name", "张三")
await interact_element("fill", "#email", "zhangsan@example.com")
await interact_element("select", "#country", options=["CN"])
await interact_element("check", "#agree")

# 提交前截图
await take_screenshot(name="before_submit")
await interact_element("click", "button[type='submit']")

# 等待结果出现
await wait_for_element(selector=".success-message")

# 验证结果
await analyze_page()
await take_screenshot(name="after_submit")
```

---

## API 参考

### 浏览器控制

#### `init_browser(headless=False, viewport_width=1280, viewport_height=720)`
初始化浏览器会话

```python
await init_browser(headless=False)  # 显示浏览器窗口
await init_browser(headless=True)   # 无头模式
```

#### `navigate_to(url, wait_until="networkidle", wait_for_selector=None, wait_seconds=0)`
导航到指定 URL

```python
# 基础用法
await navigate_to(url="https://github.com")

# 等待页面特定元素
await navigate_to(
    url="https://example.com",
    wait_for_selector=".main-content"
)

# 等待动态加载
await navigate_to(
    url="https://example.com",
    wait_until="domcontentloaded",
    wait_seconds=3
)
```

#### `take_screenshot(name="screenshot", full_page=False)`
截图

```python
await take_screenshot(name="homepage")        # 普通截图
await take_screenshot(name="full", full_page=True)  # 全页截图
```

#### `cleanup()`
清理所有资源（重要！任务完成后务必调用）

```python
await cleanup()
```

### 页面分析

#### `analyze_page()`
分析当前页面结构，返回所有可交互元素

```python
result = await analyze_page()
# 返回:
# {
#   "success": True,
#   "summary": {"buttons": 15, "links": 120, "inputs": 2, ...},
#   "element_map": {...}
# }
```

#### `get_element_info(selector)`
获取指定元素的详细信息

```python
info = await get_element_info(selector="#username")
# 返回: {"tag": "INPUT", "text": "", "attributes": {...}, "visible": True, ...}
```

#### `find_elements(pattern, search_in="text")`
查找包含特定文本的元素

```python
# 按文本搜索
await find_elements(pattern="登录", search_in="text")

# 按角色搜索
await find_elements(pattern="button", search_in="role")
```

### 元素交互

#### `interact_element(action, selector, value=None, options=None, timeout=10000)`

| action | 说明 | 示例 |
|--------|------|------|
| `click` | 单击 | `{"action": "click", "selector": "#btn"}` |
| `dblclick` | 双击 | `{"action": "dblclick", "selector": ".item"}` |
| `rightclick` | 右键 | `{"action": "rightclick", "selector": ".item"}` |
| `fill` | 填充文本 | `{"action": "fill", "selector": "#input", "value": "hello"}` |
| `type` | 逐字输入 | `{"action": "type", "selector": "#input", "value": "hello"}` |
| `select` | 下拉选择 | `{"action": "select", "selector": "select", "options": ["A"]}` |
| `hover` | 悬停 | `{"action": "hover", "selector": ".menu"}` |
| `check` | 勾选 | `{"action": "check", "selector": "#agree"}` |
| `uncheck` | 取消勾选 | `{"action": "uncheck", "selector": "#agree"}` |

```python
# 点击按钮
await interact_element(action="click", selector="button[type='submit']")

# 输入文本
await interact_element(action="fill", selector="#search", value="Python")

# 选择下拉选项
await interact_element(action="select", selector="#country", options=["CN", "US"])
```

### 辅助工具

#### `wait_for_timeout(seconds=1)`
等待指定时间（用于动态内容加载）

```python
await wait_for_timeout(seconds=3)  # 等待 3 秒
```

#### `wait_for_element(selector, timeout=15000, state="visible")`
等待指定元素出现

```python
# 等待元素可见
await wait_for_element(selector=".content-loaded", timeout=20000)

# 等待元素消失
await wait_for_element(selector=".loading", state="hidden")
```

#### `scroll_page(direction="down", amount=1, selector=None)`
滚动页面

```python
await scroll_page(direction="down", amount=5)  # 向下滚动 5 次
await scroll_page(direction="up", amount=2)   # 向上滚动 2 次
await scroll_page(selector="#footer")         # 滚动到页脚
```

#### `dismiss_popup(selector=None)`
关闭弹窗/广告

```python
# 自动尝试常见关闭按钮
await dismiss_popup()

# 指定关闭按钮
await dismiss_popup(selector=".modal-close, button:has-text('关闭')")
```

### 脚本生成

#### `generate_script(task, language="python")`
根据任务描述生成自动化脚本

```python
script = await generate_script(
    task="登录 GitHub 并搜索 Python 仓库",
    language="python"
)
print(script["filepath"])  # 生成的脚本文件路径
```

---

## 架构图

```
用户请求 ── "帮我登录 GitHub 并搜索仓库"
    │
    ▼
┌─────────────────────────────────────────┐
│           MCP Client (Claude)            │
└────────────────────┬────────────────────┘
                     │ Tool Calls
                     ▼
┌─────────────────────────────────────────┐
│             Surfer Skill                │
├─────────────────────────────────────────┤
│  init_browser()      →  启动浏览器        │
│  navigate_to()        →  打开网页        │
│  analyze_page()       →  分析页面结构    │
│  interact_element()   →  执行操作        │
│  take_screenshot()    →  截图保存        │
│  generate_script()    →  生成脚本        │
│  scroll_page()        →  滚动页面        │
│  wait_for_element()   →  等待元素        │
│  dismiss_popup()      →  关闭弹窗        │
│  cleanup()            →  清理资源        │
└────────────────────┬────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────┐
│          Playwright Browser             │
│        (Chromium / Firefox / WebKit)     │
└─────────────────────────────────────────┘
```

---

## 工具清单

| 工具 | 说明 |
|------|------|
| `init_browser` | 初始化浏览器会话 |
| `navigate_to` | 导航到指定网页（支持动态渲染） |
| `analyze_page` | 分析页面结构，提取所有可交互元素 |
| `get_element_info` | 获取指定元素的详细信息 |
| `find_elements` | 查找包含特定文本的元素 |
| `interact_element` | 与页面元素交互（click / fill / type / select / hover...） |
| `take_screenshot` | 截取当前页面 |
| `generate_script` | 根据任务描述生成自动化脚本 |
| `cleanup` | 清理所有资源 |
| `wait_for_timeout` | 等待指定时间（用于动态内容加载） |
| `scroll_page` | 滚动页面（用于加载更多内容） |
| `dismiss_popup` | 关闭弹窗/广告 |
| `wait_for_element` | 等待指定元素出现 |

---

## 项目结构

```
surfer-skill/
├── SKILL.md              # Skill 定义（AI 读取此文件）
├── surfer_skill/
│   ├── __init__.py       # 入口
│   ├── browser.py        # 浏览器管理
│   ├── analyzer.py       # 页面分析
│   ├── config.py         # 配置
│   ├── executor.py       # 脚本执行
│   ├── script_generator.py # 脚本生成
│   └── tools.py          # 工具函数
├── mcp_server.py         # MCP 服务器
├── pyproject.toml
├── requirements.txt
└── README.md
```

---

## 最佳实践

1. **先分析再操作**：始终先用 `analyze_page()` 了解页面结构
2. **选择器优先**：使用 ID 和属性选择器，避免模糊选择器
3. **动态等待**：使用 `wait_for_element` 或 `wait_seconds` 处理动态加载
4. **关键截图**：在关键步骤截图，便于调试和验证
5. **记得清理**：任务完成后调用 `cleanup()` 释放资源

---

## 局限性

| 限制 | 说明 |
|------|------|
| **验证码** | 无法自动处理滑块验证码、图像验证码 |
| **多标签页** | 需要显式管理标签页切换 |
| **文件上传** | 需要额外的文件路径配置 |
| **支付流程** | 无法处理第三方支付流程 |

---

## 路线图

- [x] 浏览器初始化和控制
- [x] 页面分析和元素提取
- [x] 元素交互（点击、输入、选择）
- [x] 截图功能
- [x] 脚本生成
- [x] 动态渲染页面支持
- [ ] 多标签页管理
- [ ] 文件上传支持
- [ ] API 密钥认证
- [ ] 更多浏览器引擎支持

---

## 贡献

欢迎提交 Issue 和 Pull Request！请阅读 [CONTRIBUTING.md](CONTRIBUTING.md) 了解更多。

```bash
git clone https://github.com/L3n3L/surfer-skill.git
cd surfer-skill
pip install -e ".[dev]"
```

---

## 致谢

本项目受以下优秀项目启发：

- [boss-skill](https://github.com/nicepkg/boss-skill) — AgentSkills 开放标准的开创者
- [Model Context Protocol](https://modelcontextprotocol.io) — MCP 协议设计
- [Playwright](https://playwright.dev) — 强大的浏览器自动化框架

---

## License

[MIT](LICENSE) © [L3n3L](https://github.com/L3n3L)

---

## English

**Surfer** is an MCP Skill that enables AI to autonomously browse the web, perform actions, and extract data.

### Features

- Smart page analysis — auto-identify interactive elements
- Multi-action support — click, double-click, input, select, hover, check
- Dynamic rendering support — handle Vue/React SPA pages
- Screenshot取证 — record operation process for debugging
- Script generation — auto-generate reusable Python scripts
- Batch execution — support loop tasks and batch operations

### Install

```bash
pip install playwright
playwright install chromium
pip install -e .
```

### Quick Start

```
/surfer Help me log into GitHub
/surfer Scroll down and extract all product listings
/surfer Extract the top 10 news titles from Hacker News
```

See [SKILL.md](SKILL.md) for full documentation.
