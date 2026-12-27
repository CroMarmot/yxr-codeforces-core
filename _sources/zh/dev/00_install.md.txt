# 安装

## 克隆仓库

```bash
git clone git@github.com:CroMarmot/yxr-codeforces-core.git
cd yxr-codeforces-core
```

## 创建虚拟环境

```bash
python3 -m venv venv
```

## 启用虚拟环境

```bash
. venv/bin/activate
```

## 安装依赖

```bash
pip3 install .
pip3 install .[dev]
```

## 构建

```bash
python -m build
```

## .vscode 配置

```
  "files.watcherExclude": {
    ".pytest_cache/**": true,
    "tests/unit/mock/**": true,
  }
```
