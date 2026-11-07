"""Summarise results.json against refs.json: one row per case and kernel."""
import json
import statistics as st

res = json.load(open("results.json"))
ref = json.load(open("refs.json"))
KS = ["occt", "usdbrep", "smlibpy"]


def refs_for(case):
    return {k.split("|")[1] if "|" in k else "exact": v for k, v in ref.items() if k.split("|")[0] == case}


rows = []
cases = []
for r in res:
    if r["case"] not in cases:
        cases.append(r["case"])
for c in cases:
    rr = refs_for(c)
    for k in KS:
        runs = [r for r in res if r["case"] == c and r["kernel"] == k]
        built = [r for r in runs if r["status"] == "built" and isinstance(r.get("volume"), (int, float))]
        row = {"case": c, "kernel": k, "runs": len(runs), "built": len(built),
               "status": ",".join(sorted({r["status"] for r in runs}))}
        if len(built) < len(runs):
            errs = sorted({(r.get("error") or r["status"])[:160] for r in runs if r not in built})
            row["error"] = " | ".join(errs)
        if built:
            vs = [r["volume"] for r in built]
            row["V"] = st.mean(vs)
            row["V_spread_rel"] = (max(vs) - min(vs)) / abs(st.mean(vs)) if st.mean(vs) else None
            row["A"] = st.mean([r["area"] for r in built])
            row["faces"] = sorted({r.get("faces") for r in built})
            row["valid"] = sorted({r.get("valid") for r in built})
            row["bodies"] = sorted({str(r.get("bodies")) for r in built})
            row["t_s"] = round(st.mean([r.get("total_s", 0) for r in built]), 2)
            if rr:
                best = min(rr.items(), key=lambda kv: abs(row["V"] - kv[1]["volume"]))
                row["ref_kind"] = best[0]
                row["dV_rel"] = (row["V"] - best[1]["volume"]) / best[1]["volume"]
                row["dA_rel"] = (row["A"] - best[1]["area"]) / best[1]["area"]
            if built[0].get("problems"):
                row["problems"] = built[0]["problems"][:2]
        rows.append(row)

json.dump(rows, open("summary.json", "w"), indent=1)


def f(x, p=3):
    return "" if x is None else (f"{x:.{p}e}" if isinstance(x, float) else str(x))


print(f"{'case':38s} {'kernel':8s} {'ok':4s} {'V':>16s} {'dV_rel':>10s} {'dA_rel':>10s} {'ref':14s} {'spread':>9s} {'faces':8s} valid  t_s  error")
for r in rows:
    print(f"{r['case'][:38]:38s} {r['kernel']:8s} {r['built']}/{r['runs']} "
          f"{(f'{r[chr(86)]:.6f}' if 'V' in r else ''):>16s} {f(r.get('dV_rel'),2):>10s} {f(r.get('dA_rel'),2):>10s} "
          f"{r.get('ref_kind',''):14s} {f(r.get('V_spread_rel'),1):>9s} {str(r.get('faces',''))[:8]:8s} "
          f"{str(r.get('valid',''))[:6]:6s} {r.get('t_s','')}  {r.get('error','')[:150]}")
