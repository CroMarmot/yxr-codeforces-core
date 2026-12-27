# 文档

从代码自动生成文档。英文文档位于 `docs/` 根目录，中文文档位于 `docs/zh/`，页面侧边栏顶部可以切换中英文。

```bash
sphinx-apidoc -f -o docs/ codeforces_core/
```

该命令会强制覆盖已有文件

## 生成静态 HTML 文档

```bash
cd docs
make html
```

输出文件位于 `./docs/_build/html/`

## 实时预览文档

```bash
cd docs && make clean && cd .. && sphinx-apidoc -f -o docs/ codeforces_core/ && cd docs && make html && cd ..
```

## rst 示例

https://docutils.sourceforge.io/docs/user/rst/quickstart.html

https://docutils.sourceforge.io/docs/user/rst/quickref.html

https://www.sphinx-doc.org/en/master/usage/extensions/autodoc.html#module-sphinx.ext.autodoc

rst py function:

https://www.sphinx-doc.org/en/master/usage/restructuredtext/domains.html#directive-py-function
