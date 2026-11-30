# -*- coding: utf-8 -*-
"""导出「和财务部共享 / 美国UPS邮编分区」为本地 邮编前3位→美国分区 映射。

Colab 4.1.1：ws 有两列 `美国邮编区段`（形如 `100-149,203&205`：逗号分隔、
`a-b` 区间、`a&b` 两值）与 `美国分区`；把区段展开成每个 3 位邮编前缀，US 订单按
邮编前 3 位左连接得到美国分区。

用法：
  uv run python tongtool_order_cost/scripts/fetch_us_zip_zone.py --out tongtool_order_cost/out/us_zip_zone.csv
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tongtool_order_cost import gsheets  # noqa: E402


def _retry(fn, n=6):
    for i in range(n):
        try:
            return fn()
        except Exception:
            if i == n - 1:
                raise
            time.sleep(5)


def expand_zip_segments(spec: str) -> list[int]:
    """展开 `100-149,203&205` → [100..149, 203, 205]（与 Colab cell 061 一致）。"""
    x = str(spec).replace(" ", "")
    out: list[int] = []
    for part in x.split(","):
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            out.extend(range(int(a), int(b) + 1))
        elif "&" in part:
            a, b = part.split("&", 1)
            out += [int(a), int(b)]
        else:
            out.append(int(part))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--book", default="和财务部共享")
    ap.add_argument("--ws", default="美国UPS邮编分区")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    gc = _retry(gsheets.client)
    sh = _retry(lambda: gc.open(args.book))
    vals = _retry(lambda: sh.worksheet(args.ws).get_all_values())
    if not vals:
        raise SystemExit("美国UPS邮编分区表为空")
    hdr = vals[0]
    for col in ("美国邮编区段", "美国分区"):
        if col not in hdr:
            raise SystemExit(f"缺列 {col}；现有 {hdr}")
    ci_seg, ci_zone = hdr.index("美国邮编区段"), hdr.index("美国分区")
    mapping: dict[str, str] = {}
    bad = 0
    for row in vals[1:]:
        seg = row[ci_seg].strip() if ci_seg < len(row) else ""
        zone = row[ci_zone].strip() if ci_zone < len(row) else ""
        if not seg or not zone:
            continue
        try:
            nums = expand_zip_segments(seg)
        except (TypeError, ValueError):
            bad += 1
            continue
        for n in nums:
            z = str(n).zfill(3)
            prev = mapping.get(z)
            if prev and prev != zone:
                raise SystemExit(f"邮编前缀 {z} 分区冲突: {prev} vs {zone}")
            mapping[z] = zone
    if not mapping:
        raise SystemExit("展开后映射为空")
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["美国邮编前3位", "美国分区"])
        w.writeheader()
        for z in sorted(mapping):
            w.writerow({"美国邮编前3位": z, "美国分区": mapping[z]})
    print(f"wrote {out} rows={len(mapping)} bad_segments={bad}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
