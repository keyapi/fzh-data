#!/usr/bin/env python3
"""按 通途SKU + 仓库 批量取「绍兴发货成本 / 头程 / 国外加工成本」。

复用 EN 生产现有白名单接口
`tongtool_integration...tongtool_cost_review.process_order_excel_for_costs`
（列表上传口径：含 -Cover/-Foam/-PPCOTTON 后缀矩阵、-N 拆单 1/N 系数、绍兴总成本兜底）。
只读：接口不落库。

凭证：从父仓库 EN_API/.env 读 ERP_API_KEY / ERP_API_SECRET
（worktree 里没有 .env，请在主仓库目录运行，或用 --root 指定）。

用法：
    uv run python docs/research/2026-11-30-tongtool-three-cost-client.py \
        --rows '[{"通途SKU":"TT0031014K0062875-1","仓库":"美东-CENTRADE"}]'
    uv run python ... --csv in.csv --out three_costs.xlsx   # 输入列需含 通途SKU/仓库
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import re

import pandas as pd
import requests

METHOD = (
    "tongtool_integration.tongtool_integration.doctype."
    "tongtool_cost_review.tongtool_cost_review.process_order_excel_for_costs"
)
OUT_COLS = [
    "ERP物料编码", "通途SKU", "仓库", "绍兴发货方式",
    "绍兴发货成本", "头程费用", "加工成本", "拆包系数", "拆包系数状态",
]


def load_env(path: str) -> dict:
    out: dict[str, str] = {}
    if not os.path.exists(path):
        raise FileNotFoundError(f"找不到凭证文件：{path}")
    # 不用 source：BOM/畸形值会出问题；逐行匹配最稳。
    with open(path, encoding="utf-8-sig") as fh:
        for line in fh:
            m = re.match(r"\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)", line)
            if m:
                out[m.group(1)] = m.group(2).strip().strip('"').strip("'")
    return out


def get_three_costs(rows: list[dict], *, base: str, key: str, secret: str) -> pd.DataFrame:
    buf = io.BytesIO()
    pd.DataFrame(rows).to_excel(buf, index=False)
    b64 = base64.b64encode(buf.getvalue()).decode()
    resp = requests.post(
        f"{base.rstrip('/')}/api/method/{METHOD}",
        headers={"Authorization": f"token {key}:{secret}"},
        json={"file_content": "data:application/vnd.openxmlformats-officedocument.spreadsheetml.sheet;base64," + b64},
        timeout=180,
    )
    resp.raise_for_status()
    js = resp.json()
    if not js.get("success"):
        raise RuntimeError(f"接口返回失败：{js}")
    raw = js["file_content"].split(",", 1)[1]
    out = pd.read_excel(io.BytesIO(base64.b64decode(raw)))
    return out[[c for c in OUT_COLS if c in out.columns]]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=r"D:\Work\赛狐\Cursor", help="父仓库目录（含 EN_API/.env）")
    ap.add_argument("--env", default=None, help="凭证 .env 路径，默认 <root>/EN_API/.env")
    ap.add_argument("--base", default="https://erpnext.vilavi.cn")
    ap.add_argument("--rows", default=None, help='JSON: [{"通途SKU":..,"仓库":..}, ...]')
    ap.add_argument("--csv", default=None, help="输入 CSV（列含 通途SKU/仓库）")
    ap.add_argument("--out", default=None, help="输出 xlsx 路径（可选）")
    a = ap.parse_args()

    env = load_env(a.env or os.path.join(a.root, "EN_API", ".env"))
    key, secret = env.get("ERP_API_KEY"), env.get("ERP_API_SECRET")
    if not key or not secret:
        raise SystemExit("EN_API/.env 缺 ERP_API_KEY / ERP_API_SECRET")

    if a.rows:
        rows = json.loads(a.rows)
    elif a.csv:
        rows = pd.read_csv(a.csv).to_dict("records")
    else:
        raise SystemExit("需要 --rows 或 --csv")

    df = get_three_costs(rows, base=a.base, key=key, secret=secret)
    print(df.to_string(index=False))
    if a.out:
        df.to_excel(a.out, index=False)
        print(f"\n已写出：{a.out}")


if __name__ == "__main__":
    main()
