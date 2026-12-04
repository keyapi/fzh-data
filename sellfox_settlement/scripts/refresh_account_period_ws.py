#!/usr/bin/env python3
"""刷新 通途订单YYYYMM[-特殊规则] 的 账号-按应收 / 运营人员-按应收.

只改这两张 ws 的数值列；保留现有行集、维度列、标志、备注。
写前备份到 备份账号-按应收 / 备份运营人员-按应收，写后回读校验。

默认 dry-run；--execute 才写。
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import sys
import time
from pathlib import Path
from typing import Any

import pandas as pd

BASE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("bap", BASE / "build_account_period_performance.py")
bap = importlib.util.module_from_spec(spec)
sys.modules["bap"] = bap
spec.loader.exec_module(bap)

SA = Path(r"D:/Work/赛狐/Cursor/secrets/gsheets-service-account.json")
IDS_CACHE = BASE.parent / "out" / ".gs_ids.json"

ACCOUNT_WS = "账号-按应收"
OPERATOR_WS = "运营人员-按应收"

# 账号表列下标（0-based）
A = {
    "账号": 0, "运营": 1, "平台": 2, "渠道": 3, "归属": 4,
    "应收": 5, "销售": 6, "通途销售": 7, "应收账款": 8,
    "绍兴": 9, "头程": 10, "二次": 11, "尾程": 12, "海外仓": 13,
    "成本": 14, "Tax": 15, "附加费": 16,
    "应收_扣附加_扣税": 17, "剔预_扣附加_扣税": 18,
    "应收_不含税": 19, "应收_扣附加": 20,
    "剔预_不含税": 21, "剔预_扣附加": 22,
    "标志": 23, "备注": 24, "口径": 25,
}
# 运营人员表列下标
O = {
    "运营": 0, "账号数": 1,
    "应收": 2, "销售": 3, "通途销售": 4, "应收账款": 5,
    "绍兴": 6, "头程": 7, "二次": 8, "尾程": 9, "海外仓": 10,
    "成本": 11, "Tax": 12, "附加费": 13,
    "应收_扣附加_扣税": 14, "剔预_扣附加_扣税": 15,
    "应收_不含税": 16, "应收_扣附加": 17,
    "剔预_不含税": 18, "剔预_扣附加": 19,
    "标志": 20, "备注": 21, "口径": 22,
}


def _num(x: Any) -> float:
    try:
        v = float(x)
    except Exception:
        return 0.0
    if math.isnan(v) or math.isinf(v):
        return 0.0
    return v


def r2(x: Any) -> float:
    v = round(_num(x), 2)
    return 0.0 if v == 0 else v


def retry(fn, label: str, tries: int = 10):
    last = None
    for i in range(tries):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001
            last = exc
            if i == tries - 1:
                break
            delay = 15 if ("429" in str(exc) or "Quota" in str(exc)) else 2 * (i + 1)
            time.sleep(delay)
    raise RuntimeError(f"{label}: {last!r}") from last


def calc_rows(main: pd.DataFrame, production_rows: list[list[str]], period: str, special: bool, mapping: dict[str, str] | None = None) -> tuple[list[list[str]], dict[str, Any]]:
    main = main.copy()
    main["_key"] = main["渠道账号"].astype(str).str.strip().str.upper()
    by_key = main.drop_duplicates("_key").set_index("_key")
    header = production_rows[0]
    rows = production_rows[1:]
    out_rows: list[list[str]] = []
    missing: list[str] = []
    ambiguous: list[str] = []
    for row in rows:
        row = list(row) + [""] * (len(header) - len(row))
        acct = str(row[A["账号"]]).strip()
        key = acct.upper()
        if key in ("NULL", "NAN", "", "样品"):
            vals = None
        else:
            if key not in by_key.index and mapping:
                canon = mapping.get(key.lower())
                if canon:
                    key = canon.upper()
            if key in by_key.index:
                vals = by_key.loc[key]
            else:
                missing.append(acct)
                vals = None
        if vals is None:
            recv = sales = t_sales = ar = tax = sur = 0.0
            b = {k: 0.0 for k in bap.COST_BUCKETS}
            cost = 0.0
        else:
            recv = r2(vals.get("OA_应收_人民币", 0))
            sales = r2(vals.get("OA_销售额_人民币", 0))
            t_sales = r2(vals.get("订单_自然月_售价", 0))
            ar = r2(vals.get("OA_应收账款_人民币", 0))
            tax = r2(vals.get("OA_Tax_人民币", 0))
            sur = r2(vals.get("OA_附加费_人民币", 0))
            b = {k: r2(vals.get(f"成本_{k}", 0)) for k in bap.COST_BUCKETS}
            cost = r2(sum(b.values()))
        net = r2(recv + ar)
        row[A["应收"]] = recv
        row[A["销售"]] = sales
        row[A["通途销售"]] = t_sales
        row[A["应收账款"]] = ar
        row[A["绍兴"]] = b["绍兴产品"]
        row[A["头程"]] = b["头程"]
        row[A["二次"]] = b["国外二次加工"]
        row[A["尾程"]] = b["尾程"]
        row[A["海外仓"]] = b["海外仓"]
        row[A["成本"]] = cost
        row[A["Tax"]] = tax
        row[A["附加费"]] = sur
        row[A["应收_扣附加_扣税"]] = r2(recv - cost - sur - tax)
        row[A["剔预_扣附加_扣税"]] = r2(net - cost - sur - tax)
        row[A["应收_不含税"]] = r2(recv - cost)
        row[A["应收_扣附加"]] = r2(recv - cost - sur)
        row[A["剔预_不含税"]] = r2(net - cost)
        row[A["剔预_扣附加"]] = r2(net - cost - sur)
        row[A["口径"]] = (
            f"收入=OA账期{period}；成本={period[:6]}_special订单（特殊规则-写回105列，按系数列，含1.7.0）；运费保持基础值"
            if special else
            f"收入=OA账期{period}；成本={period[:6]}订单（普通写回，按系数列，不含1.7.0）；自发货按发货日、FBA按付款/销售日"
        )
        out_rows.append(row)
    meta = {"missing": missing, "ambiguous": ambiguous, "rows": len(out_rows)}
    return [header] + out_rows, meta


def calc_operator_rows(account_rows: list[list[str]], operator_rows: list[list[str]], period: str, special: bool) -> tuple[list[list[str]], dict[str, Any]]:
    header = operator_rows[0]
    rows = operator_rows[1:]
    # group account rows by operator (preserve account table's operator)
    groups: dict[str, list[list[str]]] = {}
    for row in account_rows[1:]:
        op = str(row[A["运营"]]).strip() or "待分配"
        groups.setdefault(op, []).append(row)
    out: list[list[str]] = []
    for row in rows:
        row = list(row) + [""] * (len(header) - len(row))
        op = str(row[O["运营"]]).strip() or "待分配"
        grp = groups.get(op, [])
        vals = [r2(row[O["账号数"]]) if str(row[O["账号数"]]).strip() else 0]
        # sum numeric columns from account rows; skip zero account rows for 账号数 (preserve existing count)
        def s(col: int) -> float:
            return r2(sum(_num(r[col]) for r in grp))
        row[O["应收"]] = s(A["应收"])
        row[O["销售"]] = s(A["销售"])
        row[O["通途销售"]] = s(A["通途销售"])
        row[O["应收账款"]] = s(A["应收账款"])
        row[O["绍兴"]] = s(A["绍兴"])
        row[O["头程"]] = s(A["头程"])
        row[O["二次"]] = s(A["二次"])
        row[O["尾程"]] = s(A["尾程"])
        row[O["海外仓"]] = s(A["海外仓"])
        row[O["成本"]] = s(A["成本"])
        row[O["Tax"]] = s(A["Tax"])
        row[O["附加费"]] = s(A["附加费"])
        row[O["应收_扣附加_扣税"]] = r2(s(A["应收"]) - s(A["成本"]) - s(A["附加费"]) - s(A["Tax"]))
        row[O["剔预_扣附加_扣税"]] = r2(s(A["应收"]) + s(A["应收账款"]) - s(A["成本"]) - s(A["附加费"]) - s(A["Tax"]))
        row[O["应收_不含税"]] = r2(s(A["应收"]) - s(A["成本"]))
        row[O["应收_扣附加"]] = r2(s(A["应收"]) - s(A["成本"]) - s(A["附加费"]))
        row[O["剔预_不含税"]] = r2(s(A["应收"]) + s(A["应收账款"]) - s(A["成本"]))
        row[O["剔预_扣附加"]] = r2(s(A["应收"]) + s(A["应收账款"]) - s(A["成本"]) - s(A["附加费"]))
        row[O["口径"]] = (
            f"收入=OA账期{period}；成本={period[:6]}_special订单（特殊规则-写回105列，按系数列，含1.7.0）；运费保持基础值"
            if special else
            f"收入=OA账期{period}；成本={period[:6]}订单（普通写回，按系数列，不含1.7.0）；自发货按发货日、FBA按付款/销售日"
        )
        out.append(row)
    meta = {"operators": len(out), "groups": {k: len(v) for k, v in groups.items()}}
    return [header] + out, meta


def backup_and_write(sh, ws_title: str, values: list[list[str]], execute: bool) -> dict[str, Any]:
    gc = sh.client
    ws = sh.worksheet(ws_title)
    old = retry(lambda: ws.get_all_values(), f"read {ws_title}")
    w = max(len(r) for r in old) if old else 26
    old = [list(r) + [""] * (w - len(r)) for r in old]
    values = [list(r) + [""] * (w - len(r)) for r in values]
    backup_title = "备份" + ws_title
    titles = [w.title for w in retry(lambda: sh.worksheets(), "titles")]
    if execute:
        if backup_title in titles:
            bws = sh.worksheet(backup_title)
            bws.clear()
        else:
            bws = sh.add_worksheet(title=backup_title, rows=max(len(old) + 5, 100), cols=max(len(old[0]) + 2, 26))
        retry(lambda: bws.update(values=old, range_name=f"A1:{chr(64+len(old[0]))}{len(old)}", value_input_option="USER_ENTERED"), f"backup {ws_title}")
        retry(lambda: ws.update(values=values, range_name=f"A1:{chr(64+len(values[0]))}{len(values)}", value_input_option="USER_ENTERED"), f"write {ws_title}")
    return {"old": old, "backup": backup_title if execute else None}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--months", default="202607,202608,202609")
    ap.add_argument("--modes", default="normal,special")
    ap.add_argument("--execute", action="store_true")
    args = ap.parse_args()
    reader = bap.SheetReader(sa_json=SA, ids_cache=IDS_CACHE, cache_enabled=False)
    months = [x.strip() for x in args.months.split(",") if x.strip()]
    modes = [x.strip() for x in args.modes.split(",") if x.strip()]
    summary = []
    for month in months:
        period, start, end = bap.month_to_period(month)
        oa = bap.load_oa(reader, period)
        surcharge_tax = bap.load_surcharge_tax(reader, month)
        acc = reader.worksheet(bap.SHEET_ACCOUNT, bap.WS_ACCOUNT)
        mapping, acc_clean, duplicates = bap.build_alias_map(acc)
        oa_agg = bap.aggregate_oa(oa, mapping)
        for mode in modes:
            special = mode == "special"
            orders = bap.load_orders(reader, month, special=special)
            order_agg = bap.aggregate_order_costs(orders["orders"], pd.DataFrame(), mapping, start, end, include_window=False)
            pipeline_agg = bap.aggregate_pipeline(orders["pipeline"], mapping) if orders["pipeline"] is not None else pd.DataFrame(columns=["渠道账号"])
            main_df, _ = bap.build_main_table(acc_clean, month, oa_agg, order_agg, pipeline_agg)
            sh_name = f"通途订单{month}" + ("-特殊规则" if special else "")
            sh = retry(lambda: reader.client.open(sh_name), f"open {sh_name}")
            for ws_title, calc in [(ACCOUNT_WS, "account"), (OPERATOR_WS, "operator")]:
                old_vals = retry(lambda: sh.worksheet(ws_title).get_all_values(), f"read {ws_title}")
                if calc == "account":
                    new_vals, meta = calc_rows(main_df, old_vals, period, special, mapping)
                    if meta["missing"]:
                        print(f"  [ABORT] {ws_title} 未匹配账号: {meta['missing'][:20]}")
                        if args.execute:
                            raise SystemExit(2)
                else:
                    # account table already computed above; re-read its new values from memory
                    acct_new, _ = calc_rows(main_df, retry(lambda: sh.worksheet(ACCOUNT_WS).get_all_values(), f"read {ACCOUNT_WS}"), period, special, mapping)
                    new_vals, meta = calc_operator_rows(acct_new, old_vals, period, special)
                # diff summary (key numeric columns)
                diffs = []
                diff_specs = ([(A["成本"], "成本"), (A["应收"], "应收"), (A["应收_扣附加_扣税"], "主业绩"), (A["剔预_扣附加_扣税"], "剔预留")]
                              if calc == "account" else
                              [(O["成本"], "成本"), (O["应收"], "应收"), (O["应收_扣附加_扣税"], "主业绩"), (O["剔预_扣附加_扣税"], "剔预留")])
                for r_old, r_new in zip(old_vals[1:], new_vals[1:]):
                    for idx, label in diff_specs:
                        try:
                            ov = float(str(r_old[idx]).replace(",", "") or 0)
                            nv = float(str(r_new[idx]).replace(",", "") or 0)
                            if abs(ov - nv) > 0.02:
                                diffs.append((r_new[0], label, ov, nv))
                        except Exception:
                            pass
                IDX = A if calc == "account" else O
                def colsum(rows, idx):
                    return sum(_num(str(r[idx]).replace(",", "")) for r in rows)
                old_cost = colsum(old_vals[1:], IDX["成本"]); new_cost = colsum(new_vals[1:], IDX["成本"])
                old_primary = colsum(old_vals[1:], IDX["应收_扣附加_扣税"]); new_primary = colsum(new_vals[1:], IDX["应收_扣附加_扣税"])
                old_net = colsum(old_vals[1:], IDX["剔预_扣附加_扣税"]); new_net = colsum(new_vals[1:], IDX["剔预_扣附加_扣税"])
                print(f"[{month} {mode}] {ws_title}: rows {len(new_vals)-1}, cost {old_cost:.2f} -> {new_cost:.2f}, primary {old_primary:.2f} -> {new_primary:.2f}, 剔预留 {old_net:.2f} -> {new_net:.2f}, changed>{0.02}: {len(diffs)}, meta {meta}")
                if args.execute:
                    res = backup_and_write(sh, ws_title, new_vals, execute=True)
                    # readback verify numeric columns
                    back = retry(lambda: sh.worksheet(ws_title).get_all_values(), f"readback {ws_title}")
                    maxdiff = 0.0
                    for r_old, r_new in zip(new_vals[1:], back[1:]):
                        for idx in ((A if calc == "account" else O).values()):
                            if idx in (A["账号"], A["运营"], A["平台"], A["渠道"], A["归属"], A["标志"], A["备注"], A["口径"], O["运营"], O["标志"], O["备注"], O["口径"]): continue
                            try:
                                a = float(str(r_new[idx]).replace(",", "") or 0); b = float(str(r_old[idx]).replace(",", "") or 0)
                                maxdiff = max(maxdiff, abs(a-b))
                            except Exception:
                                pass
                    print(f"    wrote {ws_title}; backup={res['backup']}; readback maxdiff={maxdiff:.4f}")
                    if maxdiff > 0.02:
                        w2 = len(res["old"][0])
                        retry(lambda: sh.worksheet(ws_title).update(values=res["old"], range_name=f"A1:{chr(64+w2)}{len(res['old'])}", value_input_option="USER_ENTERED"), f"rollback {ws_title}")
                        raise SystemExit(f"readback mismatch {ws_title} maxdiff={maxdiff}")
                    summary.append({"month": month, "mode": mode, "ws": ws_title, "cost_old": old_cost, "cost_new": new_cost, "readback_maxdiff": maxdiff, "backup": res["backup"]})
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
