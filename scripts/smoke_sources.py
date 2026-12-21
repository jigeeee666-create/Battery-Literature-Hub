"""只读连通性检查：每个来源取一篇，不写入网站数据。"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from daily_update import FETCHERS

ROOT = Path(__file__).resolve().parents[1]
config = json.loads((ROOT / "scripts" / "topics.json").read_text(encoding="utf-8"))
topic = config["topics"][0]
end = dt.datetime.now(dt.timezone.utc).date()
start = (end - dt.timedelta(days=7)).isoformat()

failed = False
for name, fetch in FETCHERS.items():
    try:
        rows = fetch(topic, start, end.isoformat(), 1)
        print(json.dumps({
            "source": name,
            "ok": True,
            "count": len(rows),
            "sample": {"doi": rows[0]["doi"], "title": rows[0]["title"]} if rows else None,
        }, ensure_ascii=False))
    except Exception as exc:
        failed = True
        print(json.dumps({"source": name, "ok": False, "error": str(exc)}, ensure_ascii=False))

if failed:
    raise SystemExit(1)
