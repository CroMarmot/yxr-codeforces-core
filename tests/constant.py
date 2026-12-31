from pathlib import Path

test_dir = Path(__file__).resolve().parent


def mock_file(filename: str) -> Path:
  return test_dir / "unit/mock" / filename
