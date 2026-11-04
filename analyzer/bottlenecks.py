"""Étape 5 : identification des goulots d'étranglement pour une version (un fichier JTL)."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu, spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from analyzer.jtl_metrics import load_jtl  # noqa: E402

RULES = {
    "sla_p95_ms": 500,          # objectif de service : 95 % des requêtes sous 500 ms
    "spike_factor": 3.0,        # une requête est un "pic" si elle dépasse 3 x la médiane
    "spike_rate_pct": 5.0,      # signalé si plus de 5 % de pics
    "dominant_share_pct": 25.0, # signalé si l'endpoint représente plus de 25 % du temps cumulé
    "contention_ratio": 1.2,    # médiane au moins 20 % plus élevée quand B est en cours
    "min_group": 30,            # taille minimale des groupes comparés
    "alpha": 0.01,
    "drift_rho": 0.2,           # corrélation latence / temps écoulé
    "error_rate_pct": 1.0,
}


def profile(df: pd.DataFrame) -> dict:
    """Profil de chaque endpoint : SLA, part du temps, pics, dérive, erreurs."""
    total_time = df["elapsed"].sum()
    out = {}
    for label, g in df.groupby("label"):
        e = g["elapsed"].to_numpy()
        p50, p95, p99 = np.percentile(e, [50, 95, 99], method="weibull")
        p50 = max(float(p50), 1.0)
        rho, p_rho = spearmanr(g["t_rel_s"], e)
        out[label] = {
            "samples": int(len(e)),
            "p50_ms": round(p50, 1),
            "p95_ms": round(float(p95), 1),
            "p99_ms": round(float(p99), 1),
            "time_share_pct": round(100 * e.sum() / total_time, 1),
            "spike_rate_pct": round(100 * float(np.mean(e > RULES["spike_factor"] * p50)), 1),
            "tail_ratio_p99_p50": round(float(p99) / p50, 2),
            "drift_rho": round(float(rho), 3),
            "drift_p": float(f"{p_rho:.3g}"),
            "error_rate_pct": round(100 * float((~g["success"]).mean()), 2),
        }
    return out


def contention(df: pd.DataFrame) -> list[dict]:
    """Pour chaque paire (A, B) : A est-il plus lent quand B est en cours à son démarrage ?"""
    df = df.copy()
    df["start_ms"] = df["timeStamp"].astype("int64") // 1_000_000
    df["end_ms"] = df["start_ms"] + df["elapsed"]
    labels = sorted(df["label"].unique())
    results = []
    for a in labels:
        ga = df[df["label"] == a]
        t = ga["start_ms"].to_numpy()
        e = ga["elapsed"].to_numpy()
        for b in labels:
            if a == b:
                continue
            gb = df[df["label"] == b]
            starts = np.sort(gb["start_ms"].to_numpy())
            ends = np.sort(gb["end_ms"].to_numpy())
            # nombre de requêtes B en cours à l'instant où chaque A démarre
            in_flight = (np.searchsorted(starts, t, side="right")
                         - np.searchsorted(ends, t, side="right"))
            with_b, without_b = e[in_flight > 0], e[in_flight == 0]
            if len(with_b) < RULES["min_group"] or len(without_b) < RULES["min_group"]:
                continue
            med_with = float(np.median(with_b))
            med_without = max(float(np.median(without_b)), 1.0)
            ratio = med_with / med_without
            _, p = mannwhitneyu(with_b, without_b, alternative="greater")
            results.append({
                "victime": a, "cause": b,
                "exposition_pct": round(100 * len(with_b) / len(e), 1),
                "mediane_avec_ms": round(med_with, 1),
                "mediane_sans_ms": round(med_without, 1),
                "ratio": round(ratio, 2),
                "p": float(f"{p:.3g}"),
                "significatif": bool(ratio >= RULES["contention_ratio"] and p < RULES["alpha"]),
            })
    return results


def diagnose(prof: dict, cont: list[dict]) -> dict:
    """Transforme les mesures en constats explicites, par endpoint."""
    findings = {label: [] for label in prof}
    for label, m in prof.items():
        if m["p95_ms"] > RULES["sla_p95_ms"]:
            findings[label].append({
                "type": "SLA_DEPASSE",
                "detail": f"p95 = {m['p95_ms']} ms, au-dessus de l'objectif de {RULES['sla_p95_ms']} ms"})
        if m["time_share_pct"] >= RULES["dominant_share_pct"]:
            findings[label].append({
                "type": "TEMPS_DOMINANT",
                "detail": f"{m['time_share_pct']} % du temps de réponse cumulé de tous les utilisateurs"})
        if m["spike_rate_pct"] >= RULES["spike_rate_pct"]:
            findings[label].append({
                "type": "PICS",
                "detail": f"{m['spike_rate_pct']} % des requêtes dépassent {RULES['spike_factor']:.0f} x la médiane "
                          f"({m['p50_ms']} ms) : comportement irrégulier, probablement deux régimes"})
        if abs(m["drift_rho"]) >= RULES["drift_rho"] and m["drift_p"] < RULES["alpha"]:
            sens = "augmente" if m["drift_rho"] > 0 else "diminue"
            findings[label].append({
                "type": "DERIVE",
                "detail": f"la latence {sens} au fil du test (rho de Spearman = {m['drift_rho']})"})
        if m["error_rate_pct"] >= RULES["error_rate_pct"]:
            findings[label].append({
                "type": "ERREURS",
                "detail": f"taux d'erreurs de {m['error_rate_pct']} %"})
    for c in cont:
        if c["significatif"]:
            findings[c["victime"]].append({
                "type": "CONTENTION",
                "detail": f"ralentit quand {c['cause']} est en cours : médiane {c['mediane_avec_ms']} ms "
                          f"au lieu de {c['mediane_sans_ms']} ms (x{c['ratio']}), "
                          f"situation rencontrée par {c['exposition_pct']} % de ses requêtes",
                "cause": c["cause"]})
    return findings


def main():
    parser = argparse.ArgumentParser(description="Goulots d'étranglement d'une version")
    parser.add_argument("jtl")
    parser.add_argument("--warmup", type=float, default=30)
    parser.add_argument("--out", help="Fichier JSON de sortie")
    args = parser.parse_args()

    df = load_jtl(args.jtl, args.warmup)
    prof = profile(df)
    cont = contention(df)
    findings = diagnose(prof, cont)

    pd.set_option("display.width", 220)
    table = pd.DataFrame.from_dict(prof, orient="index").sort_values("time_share_pct", ascending=False)
    print(f"=== Profil des endpoints : {args.jtl} ===")
    print(table[["samples", "p50_ms", "p95_ms", "p99_ms", "time_share_pct",
                 "spike_rate_pct", "tail_ratio_p99_p50", "drift_rho", "error_rate_pct"]].to_string())

    sig = [c for c in cont if c["significatif"]]
    print("\n=== Contentions significatives (victime <- cause) ===")
    if sig:
        print(pd.DataFrame(sig)[["victime", "cause", "exposition_pct", "mediane_sans_ms",
                                 "mediane_avec_ms", "ratio", "p"]].to_string(index=False))
    else:
        print("Aucune")

    print("\n=== Constats ===")
    for label in table.index:
        items = findings[label]
        print(f"\n{label} : {'aucun problème détecté' if not items else ''}")
        for f in items:
            print(f"  - [{f['type']}] {f['detail']}")

    if args.out:
        payload = {"source": args.jtl, "warmup_s": args.warmup, "regles": RULES,
                   "profil": prof, "contention": cont, "constats": findings}
        Path(args.out).write_text(json.dumps(payload, indent=2, ensure_ascii=False))
        print(f"\nAnalyse enregistrée : {args.out}")


if __name__ == "__main__":
    main()
