# -*- coding: utf-8 -*-
"""把 EN TCR「预估尾程」xlsx 转成 build-order-tabs 可用的 raw CSV。

EN TCR 上传通途订单 Excel 后的输出（表头在第 0 行，92 列，含 `最终尾程费用`）就是同一份
通途「订单详情统计」导出的订单明细，只是多了 EN 计算的尾程列。做法：
  - raw 的 `物流商运费` 列 := `最终尾程费用`（EN TCR 含历史预估的最终尾程；用户确认此为准）
  - 其余列原样保留，写成 `<out>`（build-order-tabs --raw 用）
这样 build 里「运费=组内物流商运费之和」与「尾程运费守恒（物流商运费）」都自动对最终尾程守恒。

用法：
  uv run python tongtool_order_cost/scripts/build_raw_from_tcr.py \
      --tcr "D:/Work/王忠于/成本核算/EN上传Cost Review预估尾程 只用尾程 通途非FBA订单202607 202612041152.xlsx" \
      --out tongtool_order_cost/out/snapshots/202607/raw_202607_tcr.csv
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tcr", required=True, help="EN TCR 预估尾程 xlsx（表头第0行）")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    df = pd.read_excel(args.tcr, header=0, dtype=str).fillna("")
    df.columns = [str(c).strip() for c in df.columns]
    if "最终尾程费用" not in df.columns:
        raise SystemExit(f"缺列「最终尾程费用」；现有列 {list(df.columns)}")
    if "物流商运费" not in df.columns:
        raise SystemExit("缺列「物流商运费」")
    old = pd.to_numeric(df["物流商运费"], errors="coerce").fillna(0.0)
    new = pd.to_numeric(df["最终尾程费用"], errors="coerce").fillna(0.0)
    # 最终尾程费用为空的，回退物流商运费；否则用最终尾程
    filled = new.where(new.notna() & (df["最终尾程费用"].astype(str).str.strip() != ""), old)
    df["物流商运费"] = filled.map(lambda x: f"{float(x):.6f}")
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False, encoding="utf-8-sig")
    changed = int(((old - filled).abs() > 0.005).sum())
    print(f"wrote {out} rows={len(df)} "
          f"Σ物流商运费 {old.sum():,.2f} -> Σ最终尾程 {filled.sum():,.2f} "
          f"changed_rows={changed}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
