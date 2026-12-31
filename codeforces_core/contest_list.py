import asyncio
import json
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path

import bs4
from bs4 import BeautifulSoup
from pydantic import BaseModel

from .interfaces.aiohttp_helper import AioHttpHelperInterface
from .kwargs import extract_common_kwargs
from .util import soup_findall


class CodeforcesUser(BaseModel):
  name: str
  title: str
  class__: str
  profile: str


class ContestListItem(BaseModel):
  id: int
  title: str
  authors: list[CodeforcesUser]
  start: int  # timestamp
  length: str
  participants: str
  upcoming: bool
  # only for upcoming
  registered: bool
  # ['D','1','2'], ['C']
  Div: list[str]


def parse_div(title: str) -> list[str]:
  r: list[str] = []
  if "Div." in title:
    r += ["D"]
    for i in range(1, 5):
      if re.compile("Div\\. ?" + str(i)).search(title):
        r += [str(i)]
  elif "unrated" not in title.lower():
    r += ["C"]
  return r


# 获取已解决题目统计：原始响应写入 solved_path，返回解析后的 JSON
async def async_solved_count(http: AioHttpHelperInterface, solved_path: str) -> object:
  solved_string = await http.async_post("/data/contests", {"action": "getSolvedProblemCountsByContest"}, csrf=True)
  solved_json = json.loads(solved_string)
  await asyncio.to_thread(Path(solved_path).write_text, solved_string)
  return solved_json


# [day:]hour:minutes
def ddhhmm2seconds(length: str) -> int:
  s = length.split(":")
  days = int(s[0]) if len(s) == 3 else 0  # noqa: PLR2004
  hours = int(s[-2])
  minutes = int(s[-1])
  return int(timedelta(days=days, hours=hours, minutes=minutes).total_seconds())


def is_contest_running(item: ContestListItem) -> bool:
  start = item.start
  end = start + ddhhmm2seconds(item.length)
  now = int(datetime.now(tz=UTC).timestamp())
  return now >= start and now < end


class ContestList(BaseModel):
  upcomming: list[ContestListItem]
  history: list[ContestListItem]


def parse_contest_list(el: bs4.Tag, upcoming: bool, **kw: object) -> list[ContestListItem]:
  logger = extract_common_kwargs(**kw).logger
  contests: list[ContestListItem] = []

  for c in soup_findall(el, "tr", {"data-contestid": True}):
    try:
      cid = int(c.attrs["data-contestid"])
      td = soup_findall(c, "td")
      title = td[0].text.lstrip().splitlines()[0]
      authors: list[CodeforcesUser] = [
          CodeforcesUser(
              class__=a.attrs["class"][1],
              profile=a.attrs["href"],
              title=a.attrs["title"],
              name=a.get_text().strip(),
          ) for a in soup_findall(td[1], "a")
      ]
      start_str = soup_findall(td[2], "span")[0].text
      start = int(datetime.strptime(str(start_str) + "+0300", "%b/%d/%Y %H:%M%z").timestamp())  # Russian + 3hours
      length = td[3].text.strip()
      participants = ""
      registered = False

      if upcoming:
        # Registration completed x17284
        # Register » x1521 Until closing 4 days
        # Before registration 3 days
        msg: str = re.sub("\\s+", " ", td[5].getText().strip())
        if msg.startswith("Registration completed"):  # 完成注册
          registered = True
        elif msg.startswith(("Before registration", "Register")):  # Before registration 3 days 还未开放注册 注册人数
          registered = False

        if msg.startswith(("Registration completed", "Register")):  # 开放注册
          renshu = soup_findall(td[5], "a", class_="contestParticipantCountLinkMargin")
          if len(renshu) == 1:
            participants = renshu[0].get_text().strip().lstrip("x")
      else:  # 历史
        participants = re.sub("\\s+", " ", td[5].get_text().strip().lstrip("x"))

      contests.append(
          ContestListItem(
              id=cid,
              title=title,
              authors=authors,
              start=start,
              length=length,
              participants=participants,
              registered=registered,
              upcoming=upcoming,
              Div=parse_div(title),
          ))
    except Exception:
      logger.exception("failed to parse contest row")
  return contests


def parse_contest_list_page(html_str: str, **kw: object) -> ContestList:
  logger = extract_common_kwargs(**kw).logger
  soup = BeautifulSoup(html_str, features="lxml")
  # doc = html.fromstring(html_str)
  # tables = typedxpath(doc, './/div[@class="datatable"]')
  tables = soup_findall(soup, "div", class_="datatable")
  upcoming = parse_contest_list(tables[0], upcoming=True)

  # count contests
  if len(soup_findall(tables[1], "tr", {"data-contestid": True})) == 0:
    logger.error("[!] Contest is running or countdown")
  else:
    history = parse_contest_list(tables[1], upcoming=False)

  if not history:
    logger.error("? list1 is empty")
    return ContestList(upcomming=upcoming, history=[])
  return ContestList(upcomming=upcoming, history=history)


# This function is to simulate web request, do not do the cache
async def async_contest_list(http: AioHttpHelperInterface, page: int = 1, **kw: object) -> ContestList:
  """
  This method will use ``http`` for get contests page, you can both login or not login

  :param page: the page in url

  :returns: the result

  Examples:

  .. code-block::

      import asyncio
      from codeforces_core.httphelper import HttpHelper
      from codeforces_core.contest_list import async_contest_list

      async def demo():
        # http = HttpHelper(token_path='/tmp/cache_token', cookie_jar_path='/tmp/cache_cookie_jar')
        http = HttpHelper(token_path='', cookie_jar_path='')
        await http.open_session()
        # you can login before get list
        result = await async_contest_list(http=http)
        for c in result.upcomming[:5]:
            print(c)
        for c in result.history[:5]:
            print(c)
        await http.close_session()

      asyncio.run(demo())

  """
  html_str = await http.async_get(f"/contests/page/{page}?complete=true")
  return parse_contest_list_page(html_str, **kw)
