from typing import cast

import bs4
from lxml import html
from lxml.etree import ElementBase


def pop_element(t: ElementBase) -> str | None:
  text = t.text
  t.getparent().remove(t)
  return text


def show_message(resp: str) -> str | None:
  doc = html.fromstring(resp)
  for lines in doc.xpath('.//script[@type="text/javascript" and not(@src)]'):
    for l in lines.text.splitlines():
      if l.find('Codeforces.showMessage("') != -1:
        return l.split('"')[1]
  return None


# for mypy type check
def soup_find_bs4tag(soup: bs4.Tag, *args: object, **kwargs: object) -> bs4.Tag:
  result = soup.find(*args, **kwargs)  # type: ignore[arg-type]
  if not isinstance(result, bs4.Tag):
    msg = f"tag not found: args={args}, kwargs={kwargs}"
    raise TypeError(msg)
  return result


def soup_findall(soup: bs4.Tag, *args: object, **kwargs: object) -> list[bs4.Tag]:
  result = soup.find_all(*args, **kwargs)  # type: ignore[arg-type]
  return cast("list[bs4.Tag]", result)


def typedxpath(el: ElementBase, s: str) -> list[ElementBase]:
  return cast("list[ElementBase]", el.xpath(s))


def calc_tta(_39ce7: str) -> str:
  """根据 cookie ``39ce7`` 计算登录/设置表单需要的 ``_tta`` 校验值 (复现页面 JS 挑战算法)。"""
  n = len(_39ce7)
  c = 0
  _tta = 0
  while c < n:
    _tta = (_tta + (c + 1) * (c + 2) * ord(_39ce7[c])) % 1009
    if c % 3 == 0:
      _tta += 1
    if c % 2 == 0:
      _tta *= 2
    if c > 0:
      _tta -= (ord(_39ce7[c // 2]) // 2) * (_tta % 5)
    while _tta < 0:
      _tta += 1009
    while _tta >= 1009:  # noqa: PLR2004
      _tta -= 1009
    c += 1
  return str(_tta)
