# Doc

English docs live in `docs/`, Chinese docs live in `docs/zh/`. Use the language switch at the top of the sidebar to switch between them.

auto generate from code

```bash
sphinx-apidoc -f -o docs/ codeforces_core/
```

This will force overwriting

## Generate static html doc

```bash
cd docs
make html
```

The output file is at `./docs/_build/html/`

## Live doc

```bash
cd docs && make clean && cd .. && sphinx-apidoc -f -o docs/ codeforces_core/ && cd docs && make html && cd ..
```

## rst Examples

https://docutils.sourceforge.io/docs/user/rst/quickstart.html

https://docutils.sourceforge.io/docs/user/rst/quickref.html

https://www.sphinx-doc.org/en/master/usage/extensions/autodoc.html#module-sphinx.ext.autodoc

rst py function:

https://www.sphinx-doc.org/en/master/usage/restructuredtext/domains.html#directive-py-function
