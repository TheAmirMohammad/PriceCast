import argparse
import time
from pathlib import Path

import structlog

from pricecast import service
from pricecast.config import Settings
from pricecast.db import init_db, make_engine
from pricecast.ingest import ingest_catalog
from pricecast.sources import CATALOG
from pricecast.train import train_series

log = structlog.get_logger()


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser("pricecast")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init-db")
    i = sub.add_parser("ingest")
    i.add_argument("--online", action="store_true", help="fetch from FRED instead of the committed snapshot")
    for name in ("train", "backtest"):
        t = sub.add_parser(name)
        t.add_argument("series", nargs="?", help="series key; default all")
        t.add_argument("--as-of", help="replay: truncate history at this date")
    m = sub.add_parser("monitor")
    m.add_argument("--as-of", help="record forecasts as if today were this date")
    s = sub.add_parser("schedule", help="long-running loop: ingest+monitor daily, retrain weekly")
    s.add_argument("--once", action="store_true")
    srv = sub.add_parser("serve")
    srv.add_argument("--port", type=int, default=8000)
    a = p.parse_args(argv)

    cfg = Settings()
    engine = make_engine(cfg.database_url)
    one = getattr(a, "series", None)
    keys = [str(one)] if one else list(CATALOG)

    if a.cmd == "init-db":
        init_db(engine)
    elif a.cmd == "ingest":
        init_db(engine)
        for k in CATALOG:
            r = ingest_catalog(engine, k, cfg.data_dir, online=a.online)
            print(k, "inserted", r["inserted"], "revised", r["revised"], "jumps", r["quality"]["jumps_flagged"])
    elif a.cmd in ("train", "backtest"):
        for k in keys:
            r = train_series(engine, k, cfg, as_of=a.as_of)
            print(f"{k}: champion={r['champion']} ({r['reason']})")
            Path("benchmarks").mkdir(exist_ok=True)
            Path(f"benchmarks/backtest_{k}.md").write_text(r["report"])
            r["results"].to_csv(f"benchmarks/backtest_{k}.csv", index=False)
    elif a.cmd == "monitor":
        for k in CATALOG:
            n = service.record_forecasts(engine, k, cfg, as_of=a.as_of)
            e = service.evaluate_forecasts(engine, k)
            print(k, "recorded", n, "scored", e)
    elif a.cmd == "schedule":
        _schedule(engine, cfg, once=a.once)
    elif a.cmd == "serve":
        import uvicorn
        uvicorn.run("pricecast.api:app_factory", factory=True, host="0.0.0.0", port=a.port)


def _schedule(engine, cfg: Settings, once: bool) -> None:
    last_train = 0.0
    while True:
        init_db(engine)
        for k in CATALOG:
            try:
                ingest_catalog(engine, k, cfg.data_dir, online=True)
                if time.time() - last_train > 7 * 86400:
                    train_series(engine, k, cfg)
                service.record_forecasts(engine, k, cfg)
                service.evaluate_forecasts(engine, k)
            except Exception:
                log.exception("schedule_failed", series=k)
        if time.time() - last_train > 7 * 86400:
            last_train = time.time()
        if once:
            return
        time.sleep(86400)


if __name__ == "__main__":
    main()
