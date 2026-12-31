import json
import logging
import re
from collections.abc import AsyncIterator, Callable
from http import HTTPStatus
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

import aiohttp
import pyaes
from lxml import html
from yarl import URL

from .constants import CF_HOST
from .interfaces.aiohttp_helper import AioHttpHelperInterface
from .kwargs import extract_common_kwargs

if TYPE_CHECKING:
  from lxml.etree import _Element

default_headers = {
    "Accept": "*/*",
    "Accept-Encoding": "gzip",
    # 'User-Agent': config.conf['user_agent'], TODO
    "User-Agent":
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
}
AES_BLOCK_SIZE = 16


class RCPCRedirectionError(Exception):

  def __init__(self) -> None:
    super().__init__("RCPC redirection detected")


def add_header(newhdr: dict[str, str], headers: dict[str, str]) -> dict[str, str]:
  headers.update(newhdr)
  return headers


async def on_request_end(session: aiohttp.ClientSession, trace_request_ctx: object, params: object) -> None:
  # https://stackoverflow.com/questions/54185775/dumping-the-request-headers-with-aiohttp
  # print("Ending %s request for %s. I sent: %s" % (params.method, params.url, params.headers))
  # print('Sent headers: %s' % params.response.request_info.headers)

  # elapsed = asyncio.get_event_loop().time() - trace_request_ctx.start
  # print("[*] Request end : {}".format(elapsed))
  pass


class HttpHelper(AioHttpHelperInterface):
  session: aiohttp.ClientSession | None = None
  cookie_jar_path = ""
  cookie_jar: aiohttp.CookieJar | None = None
  token_path = ""
  logger: logging.Logger

  def __init__(self,
               cookie_jar_path: str = "",
               token_path: str = "",
               headers: dict[str, str] = default_headers,
               host: str = CF_HOST,
               **kw: object) -> None:
    # if path is empty string then won't save to any file, just store in memory
    self.cookie_jar_path = cookie_jar_path
    # if path is empty string then won't save to any file, just store in memory
    self.token_path = token_path
    self.headers = headers
    self.tokens: dict[str, str] = {}
    # TODO support cf mirror site?
    self.host = host
    self.logger = extract_common_kwargs(**kw).logger

  @staticmethod
  def load_tokens(token_path: str) -> dict[str, Any]:
    if token_path and Path(token_path).is_file():
      with Path(token_path).open() as f:
        return json.load(f)
    return {}

  @staticmethod
  def load_cookie_jar(cookie_jar_path: str) -> aiohttp.CookieJar:
    jar = aiohttp.CookieJar()
    if cookie_jar_path:
      if Path(cookie_jar_path).is_file():
        jar.load(file_path=cookie_jar_path)
      else:
        jar.save(file_path=cookie_jar_path)
    return jar

  async def open_session(self) -> aiohttp.ClientSession:
    self.cookie_jar = HttpHelper.load_cookie_jar(self.cookie_jar_path)
    self.tokens = HttpHelper.load_tokens(self.token_path)

    trace_config = aiohttp.TraceConfig()
    trace_config.on_request_end.append(on_request_end)

    self.session = await aiohttp.ClientSession(cookie_jar=self.cookie_jar, trace_configs=[trace_config]).__aenter__()
    return self.session

  async def close_session(self) -> None:
    await self.session.__aexit__(None, None, None)
    self.tokens = {}
    self.cookie_jar = None
    self.session = None

  def update_tokens(self, csrf: str, ftaa: str, bfaa: str, uc: str, usmc: str) -> None:
    self.tokens = {"csrf": csrf[:32], "ftaa": ftaa, "bfaa": bfaa, "uc": uc, "usmc": usmc}
    if self.token_path:
      with Path(self.token_path).open("w") as f:
        json.dump(self.tokens, f)

  async def async_get(self,  # noqa: C901
                      url: str,
                      headers: dict[str, str] | None = None,
                      csrf: bool = False) -> str:
    """
    发送 GET 请求并返回响应文本。

    遇到 RCPC 校验页会自动重试一次; 若 ``csrf=True`` 且已持有 csrf token, 则附加
    ``X-Csrf-Token``; 网络异常 (``aiohttp.ClientError``/``TimeoutError``) 记录日志后返回 ``None``。
    """
    if self.session is None:
      msg = "Please open_session() before async_get()"
      raise Exception(msg)
    if headers is None:
      headers = default_headers
    if csrf and "csrf" in self.tokens:
      headers = add_header({"X-Csrf-Token": self.tokens["csrf"]}, headers=headers)
    # TODO remove the feature
    if url.startswith("/"):
      url = self.host + url
    try:
      async with self.session.get(url, headers=headers) as response:
        if response.status != HTTPStatus.OK:
          msg = f"unexpected HTTP status: {response.status}"
          raise RuntimeError(msg)
        text = await response.text()
        self.check_rcpc(text)
        if self.cookie_jar_path:
          self.cookie_jar.save(file_path=self.cookie_jar_path)  # TODO move auto save to file out
        return text
    except RCPCRedirectionError:
      async with self.session.get(url, headers=headers) as response:
        if response.status != HTTPStatus.OK:
          msg = f"unexpected HTTP status: {response.status}"
          raise RuntimeError(msg) from None
        if self.cookie_jar_path:
          self.cookie_jar.save(file_path=self.cookie_jar_path)
        return await response.text()
    except (aiohttp.ClientError, TimeoutError):
      self.logger.exception("async_get failed: %s", url)
      return None

  async def async_post(self,  # noqa: C901
                       url: str,
                       data: aiohttp.FormData | dict[str, str],
                       headers: dict[str, str] | None = default_headers,
                       csrf: bool = False,
                       # 透传 aiohttp 请求参数，类型无法精确描述
                       **kwargs: Any) -> str:  # noqa: ANN401
    """
    发送 POST 请求并返回响应文本。

    其余行为与 ``async_get`` 一致: RCPC 自动重试一次, ``csrf=True`` 时在已有 token 下附加
    ``X-Csrf-Token``, 网络异常记录日志后返回 ``None``。
    """
    if self.session is None:
      msg = "Please open_session() before async_get()"
      raise Exception(msg)
    if headers is None:
      headers = default_headers
    if csrf and "csrf" in self.tokens:
      headers = add_header({"X-Csrf-Token": self.tokens["csrf"]}, headers=headers)

    # TODO remove the feature
    if url.startswith("/"):
      url = self.host + url
    try:
      async with self.session.post(url, headers=headers, data=data, **kwargs) as response:
        if response.status != HTTPStatus.OK:
          self.logger.error("resp:%s", response)
          msg = f"unexpected HTTP status: {response.status}"
          raise RuntimeError(msg)
        self.check_rcpc(await response.text())
        if self.cookie_jar_path:
          self.cookie_jar.save(file_path=self.cookie_jar_path)
        return await response.text()
    except RCPCRedirectionError:
      async with self.session.post(url, headers=headers, data=data) as response:
        if response.status != HTTPStatus.OK:
          msg = f"unexpected HTTP status: {response.status}"
          raise RuntimeError(msg) from None
        if self.cookie_jar_path:
          self.cookie_jar.save(file_path=self.cookie_jar_path)
        return await response.text()
    except (aiohttp.ClientError, TimeoutError):
      self.logger.exception("async_post failed: %s", url)
      return None

  def get_tokens(self) -> dict[str, str]:
    return self.tokens

  def get_cookie(self, host: str, key: str) -> str | None:
    d = self.cookie_jar.filter_cookies(URL(host))
    if self.cookie_jar:
      try:
        if not d:
          return None
        if key in d:
          return d[key].value
      except Exception:
        self.logger.exception("failed to get cookie")
        return None
    return None

  def check_rcpc(self, html_data: str) -> None:
    """
    检测 RCPC 反爬校验页并在需要时更新 RCPC cookie。

    页面加载 ``/aes.min.js`` 时, 从内联脚本提取并 AES-CBC 解密出 ``RCPC`` cookie,
    写入 cookie jar 后抛出 ``RCPCRedirectionError``, 作为控制流让 ``async_get`` /
    ``async_post`` 用新 cookie 重试一次。
    """
    doc = html.fromstring(html_data)
    aesmin = cast("list[_Element]", doc.xpath(".//script[@type='text/javascript' and @src='/aes.min.js']"))
    if len(aesmin) > 0:
      self.logger.debug("[+] RCPC redirection detected")
      js = cast("list[_Element]", doc.xpath(".//script[not(@type)]"))
      if len(js) == 0:
        msg = "RCPC script not found"
        raise ValueError(msg)
      keys = re.findall(r"[abc]=toNumbers\([^\)]*", js[0].text)
      for k in keys:
        if k[0] == "a":
          key = bytes.fromhex(k.split('"')[1])
        elif k[0] == "b":
          iv = bytes.fromhex(k.split('"')[1])
        elif k[0] == "c":
          ciphertext = bytes.fromhex(k.split('"')[1])
      if len(key) != AES_BLOCK_SIZE or len(iv) != AES_BLOCK_SIZE or len(ciphertext) != AES_BLOCK_SIZE:
        msg = "AES decryption error"
        raise ValueError(msg)
      c = pyaes.AESModeOfOperationCBC(key, iv=iv)
      plaintext = c.decrypt(ciphertext)
      rcpc = plaintext.hex()
      if self.cookie_jar:
        self.cookie_jar.update_cookies({"RCPC": rcpc})
        self.cookie_jar.save(file_path=self.cookie_jar_path)
      raise RCPCRedirectionError

  def create_form(self, form_data: dict[str, Any]) -> aiohttp.FormData:
    form = aiohttp.FormData()
    for k, v in form_data.items():
      form.add_field(k, v)
    return form

  # callback return (end watch?, transform result)
  async def websockets(self, url: str, callback: Callable[[Any], tuple[bool, Any]]) -> AsyncIterator[Any]:
    try:
      async with self.session.ws_connect(url) as ws:
        async for msg in ws:
          if msg.type == aiohttp.WSMsgType.TEXT:
            js = json.loads(msg.data)
            # Codeforces websocket 消息的 text 字段本身是 JSON 字符串，需要二次解析
            js["text"] = json.loads(js["text"])

            endwatch, obj = callback(js)
            yield obj
            if endwatch:
              return

          else:
            self.logger.error("wrong msg type: %s", msg.type)
            break
        return
    except (aiohttp.ClientError, ValueError):
      self.logger.exception("websockets failed: %s", url)
      return
