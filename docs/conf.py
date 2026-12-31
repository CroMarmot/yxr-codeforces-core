# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

# -- Path setup --------------------------------------------------------------

from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING

from sphinx import addnodes
from sphinx.environment.adapters.toctree import TocTree

if TYPE_CHECKING:
  from docutils import nodes
  from sphinx.application import Sphinx
  from sphinx.environment import BuildEnvironment

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


# -- Project information -----------------------------------------------------

project = "yxr-codeforces-core"
copyright = "2023, YeXiaoRain"
author = "YeXiaoRain"
from codeforces_core import __version__

release = __version__


# -- General configuration ---------------------------------------------------

extensions = [
    "myst_parser",
    "sphinx.ext.autodoc",
    "sphinx.ext.viewcode",
    "sphinx.ext.doctest",
    "sphinx.ext.autosectionlabel",
]
autosectionlabel_prefix_document = True

templates_path = ["_templates"]
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store", "tests", "steup.py"]


# -- Options for HTML output -------------------------------------------------

html_theme = "furo"
html_static_path = ["_static"]
html_css_files = ["custom.css"]

# 侧边栏加入语言切换入口
html_sidebars = {
    "**": [
        "sidebar/brand.html",
        "sidebar/search.html",
        "sidebar/scroll-start.html",
        "sidebar/language.html",
        "sidebar/navigation.html",
        "sidebar/ethical-ads.html",
        "sidebar/scroll-end.html",
        "sidebar/variant-selector.html",
    ]
}


def _compute_relations(root_doc: str, env: BuildEnvironment) -> dict[str, tuple[str | None, str | None, str | None]]:
  # 按 zh/index 的目录顺序计算 上一页/下一页 关系
  order = []
  visited = set()

  def walk(parent: str | None, docname: str) -> None:
    if docname in visited:
      return
    visited.add(docname)
    order.append((parent, docname))
    for child in env.toctree_includes.get(docname, ()):
      walk(docname, child)

  walk(None, root_doc)
  relations = {}
  for i, (parent, docname) in enumerate(order):
    prev_doc = order[i - 1][1] if i > 0 else None
    next_doc = order[i + 1][1] if i + 1 < len(order) else None
    relations[docname] = (parent, prev_doc, next_doc)
  return relations


def _setup_language_navigation(app: Sphinx) -> None:

  def set_zh_toctree(
      app: Sphinx,
      pagename: str,
      _templatename: str,
      context: dict[str, object],
      _doctree: nodes.document,
  ) -> None:
    # 中文页面使用 zh/index 的目录树，避免侧边栏混入英文目录
    if not pagename.startswith("zh/"):
      return
    env = app.env
    builder = app.builder
    root_doctree = env.get_doctree("zh/index")

    def toctree(**kwargs: object) -> str:
      resolved = []
      for node in root_doctree.findall(addnodes.toctree):
        result = TocTree(env).resolve(
            pagename,
            builder,
            node,
            prune=True,
            maxdepth=int(kwargs.get("maxdepth", 0)),
            titles_only=kwargs.get("titles_only", False),
            collapse=kwargs.get("collapse", False),
            includehidden=kwargs.get("includehidden", False),
        )
        if result is not None:
          resolved.append(result)
      if not resolved:
        return ""
      tree = resolved[0]
      for extra in resolved[1:]:
        tree.extend(extra.children)
      return builder.render_partial(tree)["fragment"]

    context["toctree"] = toctree

    # 中文页面不在 master_doc 目录树中，手动补充 上一页/下一页
    related = _compute_relations("zh/index", env).get(pagename)
    if related:
      _, prev_doc, next_doc = related
      context["prev"] = {
          "link": builder.get_relative_uri(pagename, prev_doc),
          "title": builder.render_partial(env.titles[prev_doc])["title"],
      } if prev_doc else None
      context["next"] = {
          "link": builder.get_relative_uri(pagename, next_doc),
          "title": builder.render_partial(env.titles[next_doc])["title"],
      } if next_doc else None

  app.connect("html-page-context", set_zh_toctree, priority=400)


def setup(app: Sphinx) -> None:
  _setup_language_navigation(app)
