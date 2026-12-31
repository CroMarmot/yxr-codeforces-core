from enum import StrEnum
from typing import TYPE_CHECKING, cast

import bs4
from bs4 import BeautifulSoup
from lxml import html
from pydantic import BaseModel, Field

from .interfaces.aiohttp_helper import AioHttpHelperInterface
from .kwargs import extract_common_kwargs
from .util import soup_find_bs4tag

if TYPE_CHECKING:
  from lxml.etree import _Element
  from lxml.html import HtmlMixin


class ContestProblemStatus(StrEnum):
  NOT_SUBMITTED = ""
  AC = "AC"
  ERROR = "ERROR"


class ProblemMeta(BaseModel):
  id: str = ""
  url: str = ""
  name: str = ""
  passed: str = ""  # number of passed submission in contest
  status: ContestProblemStatus = ContestProblemStatus.NOT_SUBMITTED
  time_limit_msec: int = 0
  memory_limit_kb: int = 0
  contest_id: str = ""


class ContestMeta(BaseModel):
  id: str = ""
  url: str = ""
  problems: list[ProblemMeta] = Field(default_factory=list)


class Questions(BaseModel):
  when: str
  Q: str
  A: str


class Materials(BaseModel):
  text: str
  url: str


class ContestPage(BaseModel):
  id: str
  url: str
  title: str
  problems: list[ProblemMeta]
  # questions: List[Questions]
  materials: list[Materials]


def parse_problems(resp: str, **kw: object) -> list[ProblemMeta]:
  logger = extract_common_kwargs(**kw).logger
  soup = BeautifulSoup(resp, "lxml")
  current_contest_list = soup.find("div", class_="datatable")

  if not isinstance(current_contest_list, bs4.Tag):
    msg = "contest meta datatable not found"
    raise TypeError(msg)
  trs: list[BeautifulSoup] = current_contest_list.find_all("tr")
  ret = []
  for i in range(1, len(trs)):
    tds = trs[i].find_all("td")
    namediv = tds[1].div.div
    row = ProblemMeta(
        id=tds[0].get_text().strip(),
        url=tds[0].find("a")["href"],
        name=namediv.get_text().strip(),
        passed=tds[3].get_text().split("x")[-1].strip(),
    )

    if "class" in trs[i].attrs:
      classes: str = trs[i].attrs["class"]  # mypy ?, List[str]
      if "accepted-problem" in classes:
        row.status = ContestProblemStatus.AC
      elif "rejected-problem" in classes:
        row.status = ContestProblemStatus.ERROR
    limit = tds[1].find("div", class_="notice").get_text().strip()
    if limit.startswith("standard input/output"):
      limit = limit[len("standard input/output"):].strip()
      try:
        t, m = limit.split(",")
        row.time_limit_msec = int(float(t.strip().split(" ")[0]) * 1000)
        row.memory_limit_kb = int(float(m.strip().split(" ")[0]) * 1000)
      except (ValueError, OverflowError) as e:
        logger.debug('parse_problems: failed to parse limit "%s": %s', limit, e)

    ret.append(row)
  return ret


def parse_materials(resp: str) -> list[Materials]:
  doc = html.fromstring(resp)
  captions = cast("list[_Element]", doc.xpath('.//div[@class="caption titled"]'))
  ret = []
  for c in captions:
    # caption 文本前有锚点符号，去掉首字符
    title = c.text[1:].strip()
    if title != "Contest materials":
      continue
    links = cast("list[_Element]", c.getparent().xpath(".//a[@href]"))
    for a in links:
      title_text = str(cast("HtmlMixin", html.fromstring(a.get("title"))).text_content())
      ret.append(Materials(text=title_text, url=a.get("href")))
  return ret


async def async_contest_meta(http: AioHttpHelperInterface, contest_id: str, **kw: object) -> ContestPage:
  """
  This method will use ``http`` to request ``/contest/<contest_id>``, and parse to struct result

  :param http: AioHttpHelperInterface
  :param contest_id: contest id in url

  :returns: parsed structured result

  Examples:

  .. code-block::

      import asyncio
      from codeforces_core.httphelper import HttpHelper
      from codeforces_core.contest_meta import async_contest_meta

      async def demo():
        # http = HttpHelper(token_path='/tmp/cache_token', cookie_jar_path='/tmp/cache_cookie_jar')
        http = HttpHelper(token_path='', cookie_jar_path='')
        await http.open_session()
        # you can login before request
        result = await async_contest_meta(http=http, contest_id = '1779')
        print(result.id)
        print(result.title)
        print(result.url)
        print(result.problems)
        print(result.materials)
        await http.close_session()

      asyncio.run(demo())

  """
  url = f"/contest/{contest_id}"
  resp = await http.async_get(url)
  soup = BeautifulSoup(resp, "lxml")
  ogtitle = soup_find_bs4tag(soup, "meta", property="og:title")["content"]
  if not isinstance(ogtitle, str):
    msg = "og:title not found"
    raise TypeError(msg)
  title = ogtitle[len("Dashboard -"):-len("- Codeforces")].strip()
  problems = parse_problems(resp, **kw)
  for problem in problems:
    problem.contest_id = contest_id

  return ContestPage(
      id=contest_id,
      # resp = resp,
      url=url,
      title=title,
      problems=problems,
      # questions=[],  # TODO
      materials=parse_materials(resp))
