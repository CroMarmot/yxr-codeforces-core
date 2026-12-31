import logging
from typing import cast

from pydantic import BaseModel, ConfigDict

from .constants import LIB_NAME
from .logging import create_logger


class ExtractResult(BaseModel):
  model_config = ConfigDict(arbitrary_types_allowed=True)
  logger: logging.Logger


def extract_common_kwargs(**kwargs: object) -> ExtractResult:
  # TODO env log level
  logger = kwargs["logger"] if "logger" in kwargs else create_logger(LIB_NAME)
  return ExtractResult(logger=cast("logging.Logger", logger))
