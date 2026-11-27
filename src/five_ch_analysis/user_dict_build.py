from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from five_ch_analysis.config import CONFIG_DIR, USER_DICT_PATH


def system_dict_path() -> Path:
    try:
        import sudachidict_core
    except ImportError as e:
        raise SystemExit(
            "sudachidict_core が見つかりません。"
            " five-ch と同じ環境で pip install -r requirements-dev.txt を実行してください。"
        ) from e
    path = Path(sudachidict_core.__file__).resolve().parent / "resources" / "system.dic"
    if not path.is_file():
        raise SystemExit(f"システム辞書がありません: {path}")
    return path


def build_user_dict(
    csv_path: Path = USER_DICT_PATH,
    out_path: Path = CONFIG_DIR / "user_dict.dic",
) -> None:
    if not csv_path.is_file():
        raise SystemExit(f"ユーザー辞書 CSV がありません: {csv_path}")
    system_dic = system_dict_path()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    ubuild = shutil.which("sudachipy")
    if not ubuild:
        raise SystemExit("sudachipy コマンドが見つかりません。pip install sudachipy を実行してください。")
    subprocess.run(
        [
            ubuild,
            "ubuild",
            "-o",
            str(out_path),
            "-s",
            str(system_dic),
            str(csv_path),
        ],
        check=True,
    )
    print(f"built {out_path}")