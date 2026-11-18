"""최고점 파일 입출력. 저장이 안 돼도 게임은 계속되어야 하므로 실패는 None/무시로 돌린다."""

import json
import logging
from pathlib import Path

DEFAULT_PATH = Path.home() / ".post_stamp_best.json"

log = logging.getLogger(__name__)


def load_best(path: Path = DEFAULT_PATH) -> int | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))["best"]
    except FileNotFoundError:
        return None
    except (OSError, ValueError, KeyError, TypeError) as exc:
        log.warning("최고점 파일을 읽지 못함: %s", exc)
        return None
    return value if isinstance(value, int) and value >= 0 else None


def save_best(score: int, path: Path = DEFAULT_PATH) -> None:
    try:
        path.write_text(json.dumps({"best": score}), encoding="utf-8")
    except OSError as exc:
        log.warning("최고점 파일을 저장하지 못함: %s", exc)
