# 自动化测试

```bash
pytest -v tests/unit
# 运行前先配置 `tests/e2e/e2e_test_config.py`
pytest -v tests/e2e
```

## 覆盖率测试

```bash
python -m pytest --cov-report html --cov=codeforces_core tests/
# 或
python -m pytest --cov-report html --cov=codeforces_core tests/unit
# 或
python -m pytest --cov-report html --cov=codeforces_core tests/e2e
```

输出位于 `htmlcov`

## 静态类型检查

```bash
mypy --ignore-missing-imports codeforces_core
```

## 静态生成

```bash
stubgen codeforces_core
```
