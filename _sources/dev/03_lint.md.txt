# Lint

Auto formatting

```bash
ruff format codeforces_core tests
ruff check --fix codeforces_core tests
```

## 文档字符串策略

本项目是小型的黑盒式 API 库，函数/方法签名与返回的 Pydantic 类型已能表达大部分行为，因此：

- 全局忽略 `D100`~`D107`（不强制逐符号 docstring），也无需为测试、内部辅助函数补文档
- `D205` 保持启用，只约束已有 docstring 的格式（摘要行与正文之间空一行）
- 仅在存在非显然约定时补充说明：边界条件、副作用、异常语义、页面解析怪癖等，不复述参数与返回类型
- 用户使用说明以 `docs/user/` 的 RST 示例和 API 文档为主
