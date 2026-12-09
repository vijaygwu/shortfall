"""shortfall-demo CLI. Subcommands are filled in by the jobs module.

  shortfall-demo init-db            create tables
  shortfall-demo seed [--reset]     generate demo customers and set the clock
  shortfall-demo daily              advance the demo clock one day, refresh forecasts
  shortfall-demo refresh            refresh forecasts for today without advancing
  shortfall-demo metrics            run the backtest and store model metrics
  shortfall-demo web                run the web server (uses $PORT)
"""
from __future__ import annotations

import argparse
import os


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="shortfall-demo")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init-db")
    s = sub.add_parser("seed")
    s.add_argument("--reset", action="store_true")
    s.add_argument("--if-empty", action="store_true", help="seed only if there are no customers")
    sub.add_parser("daily")
    sub.add_parser("refresh")
    sub.add_parser("metrics")
    sub.add_parser("web")
    args = p.parse_args(argv)

    from .db import create_all, get_engine
    engine = get_engine()
    if args.cmd == "init-db":
        create_all(engine)
    elif args.cmd == "web":
        import uvicorn
        uvicorn.run("shortfall_demo.web.app:app", host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
    else:
        from . import jobs  # implemented in jobs.py
        create_all(engine)
        if args.cmd == "seed":
            jobs.seed(engine, reset=args.reset, if_empty=args.if_empty)
        elif args.cmd == "daily":
            jobs.advance_day(engine)
        elif args.cmd == "refresh":
            jobs.refresh(engine)
        elif args.cmd == "metrics":
            jobs.compute_metrics(engine)


if __name__ == "__main__":
    main()
