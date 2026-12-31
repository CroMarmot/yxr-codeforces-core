from abc import abstractmethod
from collections.abc import AsyncIterator, Callable
from typing import Any, Protocol

import aiohttp


class AioHttpHelperInterface(Protocol):

  @abstractmethod
  def create_form(self, form_data: dict[str, Any]) -> aiohttp.FormData:
    raise NotImplementedError

  @abstractmethod
  async def async_get(self, url: str, headers: dict[str, str] | None = None, csrf: bool = False) -> str:
    raise NotImplementedError

  @abstractmethod
  async def async_post(self,
                       url: str,
                       data: aiohttp.FormData | dict[str, str],
                       headers: dict[str, str] | None = None,
                       csrf: bool = False,
                       # 透传 aiohttp 请求参数，类型无法精确描述
                       **kwargs: Any) -> str:  # noqa: ANN401
    raise NotImplementedError

  @abstractmethod
  def update_tokens(self, csrf: str, ftaa: str, bfaa: str, uc: str, usmc: str) -> None:
    raise NotImplementedError

  @abstractmethod
  async def open_session(self) -> aiohttp.ClientSession:
    raise NotImplementedError

  @abstractmethod
  def get_tokens(self) -> dict[str, str]:
    raise NotImplementedError

  @abstractmethod
  def get_cookie(self, host: str, key: str) -> str | None:
    raise NotImplementedError

  @abstractmethod
  async def close_session(self) -> None:
    raise NotImplementedError

  # TODO move call back out
  @abstractmethod
  async def websockets(self, url: str, callback: Callable[[Any], tuple[bool, Any]]) -> AsyncIterator[Any]:
    raise NotImplementedError
    # mypy type hint https://github.com/python/mypy/issues/5070
    yield 0
