import logging
from secrets import choice

from lxml import html
from lxml.html import HtmlElement
from pydantic import BaseModel

from codeforces_core.constants import CF_HOST

from .interfaces.aiohttp_helper import AioHttpHelperInterface
from .kwargs import extract_common_kwargs
from .util import calc_tta, typedxpath

default_login_url = "/enter?back=%2F"
CSRF_TOKEN_LENGTH = 32


class LoginResult(BaseModel):
  html: str = ""
  csrf: str = ""
  ftaa: str = ""
  bfaa: str = ""
  uc: str = ""  # user channel ?
  usmc: str = ""
  # cc: str = ''  # contest channel? TODO remove, 这个和 contest相关, 不应该和login在一起
  # pc: str = ''  # remove same reason
  success: bool = False


def is_user_logged_in(html_data: str) -> bool:
  if not html_data:
    return False
  doc = html.fromstring(html_data)
  # 非正常页面（如 Cloudflare / 反爬检查页）没有 lang-chooser，不能据此判断为已登录
  if not typedxpath(doc, './/div[@class="lang-chooser"]'):
    return False
  links = typedxpath(doc, './/div[@class="lang-chooser"]/div[not(@style)]/a[@href]')
  return not any(m.text and m.text.strip() in ("Register", "Enter") for m in links)


async def async_fetch_logged_in(http: AioHttpHelperInterface,
                                login_url: str = default_login_url,
                                **kw: object) -> tuple[bool, str]:
  """
  Auto update token

  return bool(is_logged_in), html_data
  """
  logger = extract_common_kwargs(**kw).logger

  html_data = await http.async_get(login_url)
  if not html_data:
    return False, ""
  uc, usmc, _cc, _pc, csrf_token, ftaa, bfaa = extract_channel(html_data, logger=logger)

  if is_user_logged_in(html_data=html_data):
    http.update_tokens(csrf=csrf_token, ftaa=ftaa, bfaa=bfaa, uc=uc, usmc=usmc)
    return True, html_data
  return False, ""


# No exception, handler inside
def extract_channel(html_data: str,
                    logger: logging.Logger | None = None) -> tuple[str, str, str, str, str, str, str]:
  """
  从页面提取登录/会话相关的 channel 字段。

  返回值为 ``(uc, usmc, cc, pc, csrf_token, ftaa, bfaa)``, 缺失项以空字符串填充;
  ``ftaa``/``bfaa`` 为随机生成的反爬设备指纹字段。
  """
  if not html_data:
    return "", "", "", "", "", "", ""
  doc = html.fromstring(html_data)

  def xpath_content(el: HtmlElement, s: str) -> str:
    try:
      l = typedxpath(el, s)
      return l[0].get("content") if len(l) > 0 else ""
    except Exception:
      if logger:
        logger.exception("extract_channel: failed to parse meta content")
      return ""

  uc = xpath_content(doc, './/meta[@name="uc"]')
  usmc = xpath_content(doc, './/meta[@name="usmc"]')
  cc = xpath_content(doc, './/meta[@name="cc"]')
  pc = xpath_content(doc, './/meta[@name="pc"]')
  csrf_token = ""
  try:
    raw_csrf = typedxpath(doc, './/span[@class="csrf-token"]')[0].get("data-csrf")
  except (IndexError, TypeError) as e:
    # 部分页面（如异常页/检查页）没有 csrf-token，属于正常情况，不输出异常栈
    if logger:
      logger.debug("extract_channel: csrf-token not found: %s", e)
  else:
    if raw_csrf is not None and len(raw_csrf) == CSRF_TOKEN_LENGTH:
      csrf_token = raw_csrf
    elif logger:
      logger.debug("extract_channel: invalid csrf-token")
  ftaa = "".join([choice("abcdefghijklmnopqrstuvwxyz0123456789") for x in range(18)])
  # bfaa : Fingerprint2.x64hash128
  bfaa = "".join([choice("0123456789abcdef") for x in range(32)])
  return uc, usmc, cc, pc, csrf_token, ftaa, bfaa


# TODO 已经登陆账号A, 再调用登陆账号B是不行的, 这个逻辑应该是由外部控制，调用时应该确保未登录状态
async def async_login(http: AioHttpHelperInterface,
                      handle: str,
                      password: str,
                      login_url: str = default_login_url,
                      **kw: object) -> LoginResult:
  """
  This method will use ``http`` for login request, and  :py:func:`is_user_logged_in()` for login check

  :param handle: Codeforces handle
  :param password: Codeforces password

  :returns: if it is successful post and logged

  Examples:

  .. code-block::

      import asyncio
      from codeforces_core.account import async_login, is_user_logged_in
      from codeforces_core.httphelper import HttpHelper

      async def demo():
        # http = HttpHelper(token_path='/tmp/cache_token', cookie_jar_path='/tmp/cache_cookie_jar')
        http = HttpHelper(token_path='', cookie_jar_path='')
        await http.open_session()
        result = await async_login(http=http, handle='<handle>', password='<password>')
        assert(result.success)

        html_data = await http.async_get('https://codeforces.com')
        assert(is_user_logged_in(html_data))

        await http.close_session()

      asyncio.run(demo())

  """
  logger = extract_common_kwargs(**kw).logger
  html_data = await http.async_get(login_url)
  if not html_data:
    return LoginResult()
  csrf_token, ftaa, bfaa = extract_channel(html_data, logger=logger)[4:7]

  _39ce7 = http.get_cookie(CF_HOST, "39ce7")
  _tta = calc_tta(_39ce7)
  login_data = {
      "csrf_token": csrf_token,
      "action": "enter",
      "ftaa": ftaa,
      "bfaa": bfaa,
      "handleOrEmail": handle,
      "password": password,
      "remember": "on",
      "_tta": _tta,
  }
  html_data = await http.async_post(login_url, login_data)
  if not html_data:
    return LoginResult()
  # uc, usmc, cc, pc, csrf_token, ftaa, bfaa = extract_channel(html_data)
  uc, usmc, _cc, _pc = extract_channel(html_data, logger=logger)[0:4]

  success = False
  # if check_login(result.html):
  if is_user_logged_in(html_data=html_data):
    http.update_tokens(csrf=csrf_token, ftaa=ftaa, bfaa=bfaa, uc=uc, usmc=usmc)
    success = True
  else:
    success = False

  return LoginResult(
      html=html_data,
      csrf=csrf_token,
      ftaa=ftaa,
      bfaa=bfaa,
      uc=uc,
      usmc=usmc,
      # cc=cc,
      # pc=pc,
      success=success)
