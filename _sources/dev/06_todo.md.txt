# TODO

## 异常体系整理（ruff TRY002）

当前代码多处直接 `raise Exception(...)`，涉及 `codeforces_core/httphelper.py`、`codeforces_core/url.py` 及 e2e 测试，ruff 规则 TRY002 暂时全局忽略。

后续计划：

- 新增 `codeforces_core/errors.py`，定义 `CodeforcesError(Exception)` 基类
- 按语义细分异常类型（如会话未初始化、非法参数、页面解析失败等）
- 替换现有 `raise Exception(...)`，同步更新调用方与测试，恢复 TRY002 检查
