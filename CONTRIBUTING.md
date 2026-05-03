# 贡献指南

感谢您对冲浪者项目的兴趣！我们欢迎各种形式的贡献。

## 如何贡献

### 报告问题

如果您发现了 bug 或有功能请求，请创建 [Issue](https://github.com/yourname/chonglangzhe.skill/issues)：

- 搜索现有问题，确保不是重复提交
- 使用清晰的问题描述
- 提供复现步骤和相关代码

### 提交代码

1. **Fork 本仓库**
2. **创建分支**
   ```bash
   git checkout -b feature/your-feature
   # 或修复 bug
   git checkout -b fix/your-bugfix
   ```
3. **编写代码** - 遵循项目代码规范
4. **添加测试** - 确保新增功能有对应测试
5. **提交更改**
   ```bash
   git commit -m "Add: 添加新功能"
   # 或
   git commit -m "Fix: 修复某问题"
   ```
6. **推送分支**
   ```bash
   git push origin feature/your-feature
   ```
7. **创建 Pull Request**

## 代码规范

### Python 代码风格

- 遵循 [PEP 8](https://pep8.org/)
- 使用 type hints
- 编写 docstrings
- 运行代码格式化：
  ```bash
  black .
  ruff check .
  ```

### 提交信息规范

```
<type>(<scope>): <subject>

<body>

<footer>
```

**Type 类型：**
- `feat`: 新功能
- `fix`: 修复 bug
- `docs`: 文档更改
- `style`: 代码格式（不影响功能）
- `refactor`: 重构
- `test`: 测试相关
- `chore`: 构建或辅助工具

**示例：**
```
feat(analyzer): 添加页面区域分析功能

添加了 analyze_sections 方法，可以识别页面的主要区域：
- header
- main
- footer
- aside

Closes #123
```

## 测试

```bash
# 运行所有测试
pytest

# 运行特定测试
pytest tests/test_analyzer.py

# 带覆盖率
pytest --cov=surfer_skill
```

## 许可证

通过贡献代码，您同意您的贡献将遵循 MIT 许可证。
