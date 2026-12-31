import pytest

from codeforces_core.problems import async_problems
from tests.helper.mock_aiohttp_helper import MockAioHttpHelper

pytest_plugins = ("pytest_asyncio", )


@pytest.mark.asyncio
async def test_async_problems() -> None:
  mahh = MockAioHttpHelper()

  result = await async_problems(mahh, contest_id="1779")
  assert len(result) == 8

  a = result[0]
  assert a.title == "A. Hall of Fame"
  assert a.level == "A"
  assert a.time_limit_seconds == "1"
  assert a.memory_limit_mb == "256"

  e = result[4]
  assert e.title == "E. Anya's Simultaneous Exhibition"
  assert e.level == "E"
  assert len(e.in_tc) == 2
  assert len(e.out_tc) == 2

  f = result[5]
  assert f.in_tc[0] == "2\n13 13\n1"
  assert f.out_tc[0] == "1\n1"
  assert f.in_tc[1] == "7\n5 2 8 3 4 1 31\n1 1 2 2 3 3"
  assert f.out_tc[1] == "-1"
