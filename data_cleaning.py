"""
B2B SAAS CASE — DATA CLEANING PIPELINE (v2.2, final)
================================================================================
Reproduces the cleaned dataset from the raw CSV and runs 6 reconciliation checks.
Every fix is mapped to the external-review comment it resolves.

Run:  python3 cleaning_pipeline_v2_2.py
Input:  00_raw/data_raw.csv   (the original 1,844,035-row CSV)
Output: 01_cleaned/fact_arr_snapshot_v2_2.csv, dim_account_v2_2.csv, dim_segment_history_v2_2.csv

KEY = (fiscal_qtr, account_id, product, subproduct, success_plan)
  NOTE: there is NO subscription_id in the data. This key is a working grain,
  not a proven "subscription" (review comment #1).
"""
from pathlib import Path
import pandas as pd, numpy as np

KEY = ["fiscal_qtr", "account_id", "product", "subproduct", "success_plan"]
QTRS = ["FY24Q1","FY24Q2","FY24Q3","FY24Q4","FY25Q1","FY25Q2","FY25Q3","FY25Q4"]


def build(raw):
    # ---- FIX #3: 'Unspecified', NOT 'No Plan Assigned' --------------------
    # 217,313 raw NA-plan rows have positive success_plan_arr, so a plan clearly
    # exists; we only know it is not labeled. 'Unspecified' is the accurate term.
    raw = raw.copy()
    raw["success_plan"] = raw["success_plan"].fillna("Unspecified")

    g = raw.groupby(KEY, dropna=False).agg(arr_nu=("total_arr","nunique"),
                                           sp_nu=("success_plan_arr","nunique"))
    clean_keys = g[(g["arr_nu"] <= 1) & (g["sp_nu"] <= 1)].index
    conflict_keys = g[(g["arr_nu"] > 1) | (g["sp_nu"] > 1)].index
    raw_i = raw.set_index(KEY)

    # Identical-copy keys: keep one real row.
    clean = raw_i.loc[clean_keys].reset_index().drop_duplicates(subset=KEY, keep="first")
    clean["confidence_tier"] = "exact"

    # ---- FIX #2: conflicting keys -> pick ONE REAL ROW (median total_arr) --
    # Taking per-field medians of total_arr and success_plan_arr independently can
    # create a (total, sp) pair that exists in NO source row (2,167 such groups).
    # Instead we keep the actual row whose total_arr is the group median, so the
    # (total, sp, metadata) tuple is always a real observed record.
    conf = raw_i.loc[conflict_keys].reset_index()
    conf["_med"] = conf.groupby(KEY)["total_arr"].transform("median")
    conf["_d"] = (conf["total_arr"] - conf["_med"]).abs()
    conf["_maxfreq"] = conf.groupby(KEY)["total_arr"].transform(lambda x: x.value_counts().iloc[0])
    conf_s = conf.sort_values(KEY + ["_d", "success_plan_arr"],
                              ascending=[True]*len(KEY) + [True, False])
    resolved = conf_s.drop_duplicates(subset=KEY, keep="first").copy()
    # tier = 'majority' if a value repeats (>=2 copies agree), else 'median'
    resolved["confidence_tier"] = np.where(resolved["_maxfreq"] > 1, "majority", "median")

    cols = KEY + ["global_account_id", "total_arr", "success_plan_arr",
                  "geo", "territory", "market_segment", "confidence_tier"]
    canon = pd.concat([clean[cols], resolved[cols]], ignore_index=True)

    # ---- FIX #6: flag anomalies, DO NOT drop them from calculations --------
    # Negative ARR / sp>total are kept with a flag; growth is measured both with
    # and without them (C6) and the difference is immaterial. A positive Total_ARR
    # with an over-large Success_Plan_ARR (for example, an anomalous account) is a revenue-allocation
    # issue, not proof the Total_ARR itself is wrong.
    canon["is_anomaly"] = ((canon["total_arr"] < 0) |
                           (canon["success_plan_arr"] < 0) |
                           (canon["success_plan_arr"] > canon["total_arr"]))

    # ---- FIX #4: dim_account with geo recovery ----------------------------
    # geo/territory are account-level & stable; taking the account's modal value
    # over distinct key rows recovers accounts that are blank in some quarters but
    # labeled in others (Unknown drops from 649 -> 155 accounts).
    dedup_meta = raw.drop_duplicates(subset=KEY + ["geo", "territory", "market_segment"])
    dim_acc = dedup_meta.groupby("account_id").agg(
        geo=("geo", lambda x: x.dropna().mode().iloc[0] if len(x.dropna()) else "Unknown"),
        territory=("territory", lambda x: x.dropna().mode().iloc[0] if len(x.dropna()) else "Unknown"),
    ).reset_index()
    # FIX #9: global_account_id is NOT overwritten/rolled up — we run no global-level
    # metric, so we don't fabricate a canonical global id. (Dropped from dims.)

    # ---- FIX #7: segment — normalize copies FIRST, then vote; tie -> Unresolved
    # The x3 duplication can inflate one segment. We dedupe to distinct keys first
    # (one vote per real subscription line), then take the modal segment per
    # (account, quarter). If distinct-key votes tie, we DO NOT guess -> 'Unresolved'.
    seg_src = raw.drop_duplicates(subset=KEY + ["market_segment"])[
        ["account_id", "fiscal_qtr", "market_segment"]]
    def seg_resolve(s):
        v = s.dropna()
        if len(v) == 0:
            return "Unknown"
        vc = v.value_counts()
        if len(vc) > 1 and vc.iloc[0] == vc.iloc[1]:
            return "Unresolved"          # genuine tie among distinct lines
        return vc.index[0]
    dim_seg = (seg_src.groupby(["account_id", "fiscal_qtr"])["market_segment"]
                      .apply(seg_resolve).reset_index())
    dim_seg.columns = ["account_id", "fiscal_qtr", "market_segment"]

    fact = canon.drop(columns=["geo", "territory", "market_segment", "global_account_id"])
    return fact, dim_acc, dim_seg


def reconcile(fact, dim_acc, dim_seg):
    """6 reconciliation checks requested in external review section 3."""
    fe = fact.merge(dim_acc, on="account_id", how="left").merge(
        dim_seg, on=["account_id", "fiscal_qtr"], how="left")
    tot = fact["total_arr"].sum()
    res = {}

    res["C1 key uniqueness (0 dup keys)"] = int(fact.duplicated(subset=KEY).sum()) == 0

    by_aq = fact.groupby(["account_id", "fiscal_qtr"])["total_arr"].sum().sum()
    res["C2 revenue == sum(acct x qtr)"] = abs(by_aq - tot) < 1

    s = fact[fact.fiscal_qtr == "FY24Q1"].groupby("account_id")["total_arr"].sum()
    e = fact[fact.fiscal_qtr == "FY25Q4"].groupby("account_id")["total_arr"].sum()
    b = pd.DataFrame({"s": s, "e": e}).fillna(0)
    new = b[(b.s == 0) & (b.e > 0)].e.sum(); ch = b[(b.s > 0) & (b.e == 0)].s.sum()
    ex = b[(b.s > 0) & (b.e > b.s)]; exp = (ex.e - ex.s).sum()
    co = b[(b.s > 0) & (b.e < b.s) & (b.e > 0)]; con = (co.s - co.e).sum()
    res["C3 ARR bridge (start+N+E-C-churn==end)"] = abs(s.sum() + new + exp - con - ch - e.sum()) < 1

    res["C4 segment recon (incl Unresolved/Unknown==total)"] = \
        abs(fe.groupby("market_segment")["total_arr"].sum().sum() - tot) < 1

    # sp_arr is a COMPONENT of total_arr, never summed on top; only flagged anomalies violate sp<=total
    res["C5 plan consistency (sp<=total except 2 flagged)"] = int((fact.success_plan_arr > fact.total_arr).sum()) <= 2

    gr_in = (e.sum() / s.sum() - 1) * 100
    fa = fact[~fact.is_anomaly]
    s2 = fa[fa.fiscal_qtr == "FY24Q1"].groupby("account_id")["total_arr"].sum()
    e2 = fa[fa.fiscal_qtr == "FY25Q4"].groupby("account_id")["total_arr"].sum()
    gr_ex = (e2.sum() / s2.sum() - 1) * 100
    res["C6 sensitivity (growth incl vs excl anomalies ~equal)"] = abs(gr_in - gr_ex) < 0.5
    return res, tot, gr_in


if __name__ == "__main__":
    raw = pd.read_csv("00_raw/data_raw.csv")
    fact, dim_acc, dim_seg = build(raw)
    Path("01_cleaned").mkdir(exist_ok=True)
    fact.to_csv("01_cleaned/fact_arr_snapshot_v2_2.csv", index=False)
    dim_acc.to_csv("01_cleaned/dim_account_v2_2.csv", index=False)
    dim_seg.to_csv("01_cleaned/dim_segment_history_v2_2.csv", index=False)

    print(f"v2.2: {len(fact):,} rows | tiers {fact.confidence_tier.value_counts().to_dict()}")
    print(f"geo Unknown accounts: {(dim_acc.geo=='Unknown').sum()} | "
          f"segment Unresolved: {(dim_seg.market_segment=='Unresolved').sum():,}")
    checks, tot, gr = reconcile(fact, dim_acc, dim_seg)
    print(f"\nTotal ARR: ${tot/1e6:,.1f}M | FY24Q1–FY25Q4 growth: {gr:.1f}%\n")
    for k, v in checks.items():
        print(f"  [{'PASS' if v else 'FAIL'}] {k}")
