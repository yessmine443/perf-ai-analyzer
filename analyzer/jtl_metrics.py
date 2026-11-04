"""Étape 3 : lecture d'un fichier JTL (CSV JMeter) et calcul des métriques par endpoint."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

PERCENTILES = [50, 90, 95, 99]


def load_jtl(path: str, warmup_s: float = 0) -> pd.DataFrame:
    """Charge un JTL CSV et ajoute le temps relatif depuis le début du test."""
    df = pd.read_csv(path, dtype={"label": str, "responseCode": str})
    df["success"] = df["success"].astype(str).str.lower() == "true"
    df["timeStamp"] = pd.to_datetime(df["timeStamp"], unit="ms")
    df["t_rel_s"] = (df["timeStamp"] - df["timeStamp"].min()).dt.total_seconds()
    if warmup_s > 0:
        df = df[df["t_rel_s"] >= warmup_s].copy()
    return df


def _stats(g: pd.DataFrame, duration_s: float) -> dict:
    e = g["elapsed"].to_numpy()
    failed = ~g["success"]
    row = {
        "samples": int(len(g)),
        "errors": int(failed.sum()),
        "error_rate_pct": round(100 * failed.mean(), 3),
        "mean_ms": round(float(e.mean()), 1),
        "std_ms": round(float(e.std(ddof=1)) if len(e) > 1 else 0.0, 1),
        "min_ms": int(e.min()),
        "max_ms": int(e.max()),
        "throughput_rps": round(len(g) / duration_s, 3),
        "avg_bytes": int(g["bytes"].mean()),
        "error_codes": {str(k): int(v) for k, v in
                        g.loc[failed, "responseCode"].value_counts().items()},
    }
    for p in PERCENTILES:
        row[f"p{p}_ms"] = round(float(np.percentile(e, p, method="weibull")), 1)
    return row


def compute_metrics(df: pd.DataFrame) -> tuple[pd.DataFrame, float]:
    """Métriques par label + ligne TOTAL. Débit calculé sur la fenêtre de mesure commune."""
    t0 = df["timeStamp"].min()
    t1 = (df["timeStamp"] + pd.to_timedelta(df["elapsed"], unit="ms")).max()
    duration_s = (t1 - t0).total_seconds()

    rows = {label: _stats(g, duration_s) for label, g in df.groupby("label")}
    rows["TOTAL"] = _stats(df, duration_s)
    return pd.DataFrame.from_dict(rows, orient="index"), duration_s


def check_against_jmeter(metrics: pd.DataFrame, stats_json: str) -> None:
    """Compare nos calculs avec le statistics.json du rapport HTML de JMeter."""
    ref = json.loads(Path(stats_json).read_text())
    mapping = {"samples": "sampleCount", "errors": "errorCount", "mean_ms": "meanResTime",
               "p50_ms": "medianResTime", "p90_ms": "pct1ResTime",
               "p95_ms": "pct2ResTime", "p99_ms": "pct3ResTime"}
    lines = []
    for label in metrics.index:
        key = "Total" if label == "TOTAL" else label
        if key not in ref:
            continue
        for ours, theirs in mapping.items():
            a, b = float(metrics.loc[label, ours]), float(ref[key][theirs])
            lines.append({"label": label, "metrique": ours, "python": round(a, 1),
                          "jmeter": round(b, 1), "ecart": round(a - b, 1)})
    out = pd.DataFrame(lines)
    print("\n=== Comparaison avec le rapport HTML de JMeter ===")
    print(out.to_string(index=False))
    print(f"\nÉcart absolu maximal : {out['ecart'].abs().max():.1f}")


def main():
    parser = argparse.ArgumentParser(description="Métriques de performance depuis un JTL")
    parser.add_argument("jtl", help="Chemin du fichier .jtl")
    parser.add_argument("--warmup", type=float, default=30,
                        help="Secondes à exclure au début (montée en charge). Défaut : 30")
    parser.add_argument("--out", help="Fichier JSON de sortie")
    parser.add_argument("--check-html", help="statistics.json du rapport JMeter, pour vérification")
    args = parser.parse_args()

    df = load_jtl(args.jtl, warmup_s=args.warmup)
    metrics, duration_s = compute_metrics(df)

    cols = ["samples", "errors", "error_rate_pct", "mean_ms", "p50_ms",
            "p90_ms", "p95_ms", "p99_ms", "max_ms", "throughput_rps"]
    pd.set_option("display.width", 200)
    print(f"Fichier : {args.jtl} | warm-up exclu : {args.warmup:.0f} s | "
          f"fenêtre de mesure : {duration_s:.1f} s")
    print(metrics[cols].to_string())

    if args.out:
        payload = {
            "source": args.jtl,
            "warmup_s": args.warmup,
            "duration_s": round(duration_s, 1),
            "endpoints": metrics.to_dict(orient="index"),
        }
        Path(args.out).write_text(json.dumps(payload, indent=2, ensure_ascii=False))
        print(f"\nMétriques enregistrées : {args.out}")

    if args.check_html:
        check_against_jmeter(metrics, args.check_html)


if __name__ == "__main__":
    main()
