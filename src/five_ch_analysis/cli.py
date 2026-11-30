from __future__ import annotations

import argparse
import sys

from five_ch_analysis import __version__
from five_ch_analysis.analyze import aggregate_words
from five_ch_analysis.db import connect, init_db
from five_ch_analysis.export_json import export_data_json
from five_ch_analysis.scrape_pipeline import run_scrape
from five_ch_analysis.user_dict_build import build_user_dict


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="five-ch", description="5ch prog analysis pipeline")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)

    scrape_p = sub.add_parser("scrape", help="Fetch subback and threads into SQLite")
    scrape_p.add_argument("--days", type=int, default=1, help="Period length ending yesterday")
    scrape_p.add_argument(
        "--kako-initial-limit",
        type=int,
        default=None,
        metavar="N",
        help="初回のみ: 過去ログ一覧の上から N スレの本文を取得。省略時は全件（2 回目以降は無視）",
    )

    sub.add_parser("analyze", help="Tokenize posts and rebuild word aggregates")
    sub.add_parser("export", help="Write data.json from SQLite")
    sub.add_parser(
        "build-user-dict",
        help="Build config/user_dict.dic from config/user_dict.csv (sudachipy ubuild)",
    )
    run_p = sub.add_parser("run", help="scrape → analyze → export")
    run_p.add_argument("--days", type=int, default=1)
    run_p.add_argument(
        "--kako-initial-limit",
        type=int,
        default=None,
        metavar="N",
        help="初回のみ: 過去ログ一覧の上から N スレの本文を取得。省略時は全件（2 回目以降は無視）",
    )

    args = parser.parse_args(argv)
    conn = connect()
    init_db(conn)

    if args.command == "scrape":
        limit = args.kako_initial_limit
        if limit is not None and limit < 1:
            parser.error("--kako-initial-limit must be >= 1")
        run_scrape(conn, args.days, kako_initial_limit=limit)
        print("scrape done")
    elif args.command == "analyze":
        print("analyze: tokenizing posts …", file=sys.stderr, flush=True)
        config_id = aggregate_words(conn)
        print(f"analyze done (config_id={config_id})")
    elif args.command == "export":
        export_data_json(conn)
        print("export done")
    elif args.command == "build-user-dict":
        build_user_dict()
        return 0
    elif args.command == "run":
        limit = args.kako_initial_limit
        if limit is not None and limit < 1:
            parser.error("--kako-initial-limit must be >= 1")
        run_scrape(conn, args.days, kako_initial_limit=limit)
        print("analyze: tokenizing posts …", file=sys.stderr, flush=True)
        aggregate_words(conn)
        print("export: writing data.json …", file=sys.stderr, flush=True)
        export_data_json(conn)
        print("run done")
    return 0


if __name__ == "__main__":
    sys.exit(main())