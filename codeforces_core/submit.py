from collections import defaultdict
from enum import Enum
from os import path
from typing import Any

from lxml import html
from pydantic import BaseModel, Field

from .account import is_user_logged_in
from .interfaces.AioHttpHelper import AioHttpHelperInterface
from .kwargs import extract_common_kwargs
from .url import problem_url_parse

# from .ui import BLUE, GREEN, RED, redraw
from .util import typedxpath


async def async_submit(http: AioHttpHelperInterface,
                       contest_id: str,
                       level: str,
                       file_path: str,
                       lang_id: str,
                       **kw: object) -> tuple[str, str]:
  """
  This method will use ``http`` to post submit

  :param http: AioHttpHelperInterface
  :param ws_handler: function to handler messages

  :returns: (submission_id, html_text of contest/<contest id>/my )

  Examples:

  .. code-block::

      import asyncio
      from codeforces_core.httphelper import HttpHelper
      from codeforces_core.account import async_login
      from codeforces_core.websocket import create_contest_ws_task
      from codeforces_core.submit import async_submit, display_contest_ws

      async def demo():
        # http = HttpHelper(token_path='/tmp/cache_token', cookie_jar_path='/tmp/cache_cookie_jar')
        http = HttpHelper(token_path='', cookie_jar_path='')
        await http.open_session()
        result = await async_login(http=http, handle='<handle>', password='<password>')
        assert(result.success)

        print('before submit')
        submit_id, resp = await async_submit(http, contest_id='1777', level='F', file_path='F.cpp', lang_id='73')
        print('submit id:',submit_id)

        # connect websocket before submit sometimes cannot receive message
        contest_task = create_contest_ws_task(http, contest_id='1777', ws_handler=display_contest_ws)
        print("contest ws created");

        try:
          result = await asyncio.wait_for(contest_task, timeout=30)
          print("ws is done, result:", result)
        except asyncio.TimeoutError:
          pass
        await http.close_session()

      asyncio.run(demo())

  """
  logger = extract_common_kwargs(**kw).logger

  if not contest_id or not level:
    logger.error("[!] Invalid contestID or level")
    return "", ""
  if not path.isfile(file_path):
    logger.error(f"[!] File not found : {file_path}")
    return "", ""

  token = http.get_tokens()
  submit_form = {
      "csrf_token": token["csrf"],
      "ftaa": token["ftaa"],
      "bfaa": token["bfaa"],
      "action": "submitSolutionFormSubmitted",
      "submittedProblemIndex": level,
      "programTypeId": lang_id,
  }
  url = "/contest/{}/problem/{}?csrf_token={}".format(contest_id, level.upper(), token["csrf"])
  # url = '/contest/{}/submit?csrf_token={}'.format(contest_id, token['csrf'])
  form = http.create_form(submit_form)
  form.add_field("sourceFile", open(file_path, "rb"), filename=file_path)
  logger.debug(f"{url},{submit_form}")
  resp = await http.async_post(url, form)  # 正常是 302 -> https://codeforces.com/contest/<contest id>/my
  if not is_user_logged_in(resp):
    logger.error("Login required")
    return "", resp
  doc = html.fromstring(resp)
  # 重复提交
  for e in typedxpath(doc, './/span[@class="error for__sourceFile"]'):
    if e.text == "You have submitted exactly the same code before":
      logger.error("[!] " + e.text)
      return "", resp
  # 可能是 langid 不对!!
  for e in typedxpath(doc, './/span[@class="error for__programTypeId"]'):
    logger.error("[!] " + e.text)
    if e.text == "Choose valid language":
      help_text = """
            Language ID error:
            Use `oi lang Codeforces` to check newest language id list
            Use `oi config template list --detail` to check current <template name>
            Use `oi config template modify Codeforces <template name> --langid <new lang id>` to update langid
            Modify `lang_id` also in `state.json`: `sed -ie 's/"up_lang": "<old lang id>"/"up_lang": "<new lang id>"/g' state.json`
        """
      # TODO remove lang_id in state.json
      logger.info(help_text)
    return "", resp

  submit_result_resp_analysed_arr = parse_submit_status(resp)
  if len(submit_result_resp_analysed_arr) > 0:
    status = parse_submit_status(resp)[0]
  else:
    logger.error("parse_submit_status error")
    return "", ""

  if status.url.split("/")[-1] != level.upper():
    msg = f"submission status url mismatch: {status.url}"
    raise ValueError(msg)
  return status.id, resp


class SubmissionStatus(str, Enum):
  PENDING = "PENDING"
  RUNNING = "RUNNING"
  AC = "AC"
  WA = "WA"
  TLE = "TLE"
  MLE = "MLE"
  RE = "RE"
  CE = "CE"
  IDLE = "IDLE"
  HACKED = "HACKED"
  SKIPPED = "SKIPPED"
  UNKNOWN = "UNKNOWN"


def parse_page_verdict(verdict: str) -> SubmissionStatus:
  if verdict.startswith("Running") \
      or verdict.startswith("Loading presents for flight") \
      or verdict.startswith("Loading presents onto the sleigh"):
    return SubmissionStatus.RUNNING
  if verdict.startswith("In queue") or verdict.startswith("Gifts are on the way"):
    return SubmissionStatus.PENDING
  if verdict.startswith("Accepted") or verdict.startswith("Pretests passed") \
      or verdict.startswith("Happy New Year"):
    return SubmissionStatus.AC
  if verdict.startswith("Wrong answer") or verdict.startswith("Delivered to wrong address"):
    return SubmissionStatus.WA
  if verdict.startswith("Time limit exceeded") or verdict.startswith("Stuck in sleigh traffic"):
    return SubmissionStatus.TLE
  if verdict.startswith("Memory limit exceeded") or verdict.startswith("Too many presents") \
      or verdict.startswith("Delivery list too long"):
    return SubmissionStatus.MLE
  if verdict.startswith("Runtime error") or verdict.startswith("Sleigh broke"):
    return SubmissionStatus.RE
  if verdict.startswith("Compilation error") or verdict.startswith("Sleigh can't be assembled"):
    return SubmissionStatus.CE
  if verdict.startswith("Idleness limit exceeded") or verdict.startswith("Fell asleep by the fireplace"):
    return SubmissionStatus.IDLE
  if verdict.startswith("Hacked") or verdict.startswith("Who mentioned Grinch"):
    return SubmissionStatus.HACKED
  if verdict.startswith("Skipped") or verdict.startswith("No presents this year"):
    return SubmissionStatus.SKIPPED
  return SubmissionStatus.UNKNOWN


def parse_ws_msg(msg: str) -> SubmissionStatus:
  if msg in ("TESTING", "RUNNING"):
    return SubmissionStatus.RUNNING
  if msg == "SUBMITTED":
    return SubmissionStatus.PENDING
  if msg == "OK":
    return SubmissionStatus.AC
  if msg in ("WRONG_ANSWER", "PRESENTATION_ERROR"):
    return SubmissionStatus.WA
  if msg == "TIME_LIMIT_EXCEEDED":
    return SubmissionStatus.TLE
  if msg == "MEMORY_LIMIT_EXCEEDED":
    return SubmissionStatus.MLE
  if msg in ("RUNTIME_ERROR", "CRASHED", "SECURITY_VIOLATED"):
    return SubmissionStatus.RE
  if msg in ("COMPILATION_ERROR", "INPUT_PREPARATION_CRASHED", "FAILED"):
    return SubmissionStatus.CE
  if msg == "IDLENESS_LIMIT_EXCEEDED":
    return SubmissionStatus.IDLE
  if msg in ("HACKED", "CHALLENGED"):
    return SubmissionStatus.HACKED
  if msg == "SKIPPED":
    return SubmissionStatus.SKIPPED
  return SubmissionStatus.UNKNOWN


# TODO move oiterminal code to here use model
class SubmissionPageResult(BaseModel):
  id: str = ""
  url: str = ""
  verdict: str = ""
  status: SubmissionStatus = SubmissionStatus.UNKNOWN
  time_ms: str = ""
  mem_bytes: str = ""


# status_url = f'/contest/{contest_id}/my'
# resp = await http.async_get(status_url)
# status = parse_submit_status(resp)
def parse_submit_status(html_page: str) -> list[SubmissionPageResult]:
  ret: list[SubmissionPageResult] = []
  doc = html.fromstring(html_page)
  tr = typedxpath(doc, './/table[@class="status-frame-datatable"]/tr[@data-submission-id]')
  for t in tr:
    td = t.xpath(".//td")
    submission_id = "".join(td[0].itertext()).strip()
    url = td[3].xpath(".//a[@href]")[0].get("href")
    verdict = "".join(td[5].itertext()).strip()
    status = parse_page_verdict(verdict)
    prog_time = td[6].text.strip().replace("\xa0", " ").split()[0]
    prog_mem = td[7].text.strip().replace("\xa0", " ").split()[0]
    ret.append(
        SubmissionPageResult(id=submission_id,
                             url=url,
                             verdict=verdict,
                             status=status,
                             time_ms=prog_time,
                             mem_bytes=prog_mem))
  return ret


async def async_fetch_submission_page(http: AioHttpHelperInterface,
                                      problem_url: str,
                                      **kw: object) -> list[SubmissionPageResult]:
  contest_id, problem_key = problem_url_parse(problem_url)
  # 正常是 302 -> https://codeforces.com/contest/<contest id>/my
  html_page = await http.async_get(f"/contest/{contest_id}/my")
  result = parse_submit_status(html_page)
  return list(filter(lambda o: o.url.endswith(problem_key), result))


class SubmissionWSResult(BaseModel):
  source: Any = Field(default_factory=lambda: defaultdict(dict))
  submit_id: int = 0  # 注意 这个ws返回的是int不是str
  contest_id: int = 0
  title: str = ""
  msg: str = ""
  status: SubmissionStatus = SubmissionStatus.UNKNOWN
  passed: int = 0
  testcases: int = 0
  ms: int = 0
  mem: int = 0
  date1: str = ""
  date2: str = ""
  lang_id: int = 0


# TODO 两个不同的ws(公共的和针对题目的) 似乎返回结构不同
def transform_submission(data: Any) -> SubmissionWSResult:
  d = data["text"]["d"]
  msg = d[6]
  return SubmissionWSResult(
      source=data,
      # [5973095143352889425, ???? data-a
      submit_id=d[1],  # 200625609,
      contest_id=d[2],  # 1777,
      # 1746206, ??
      title=d[4],  # 'TESTS',
      # None,
      msg=msg,  # 'TESTING', 'OK'
      status=parse_ws_msg(msg),
      passed=d[7],  # 0, ??
      testcases=d[8],  # 81, ?? 在测试过程中 这个值会增长,而d[7]一直是0,直到'OK'
      ms=d[9],  # 0,
      mem=d[10],  # 0, Bytes
      # 148217099,
      # '215020',
      date1=d[13],  # '04.04.2023 3:21:48',
      date2=d[14],  # '04.04.2023 3:21:48',
      # 2147483647,
      lang_id=d[16],  # 73,
      # 0]
  )


# return (end watch?, transform result)
def display_contest_ws(result: Any) -> tuple[bool, Any]:
  parsed_data = transform_submission(result)
  print(parsed_data)
  if parsed_data.msg != "TESTING":
    return True, parsed_data
  return False, parsed_data
