"""Étape 8 : chargement des résultats dans PostgreSQL pour le dashboard Grafana."""
import argparse
import json
import sys
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text, types

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from analyzer.jtl_metrics import load_jtl  # noqa: E402

# Axe de temps commun : 0 s = début du test, pour superposer v1 et v2
ALIGN_BASE = pd.Timestamp("2026-01-01T00:00:00Z")


def samples_frame(jtl: str, version: str) -> pd.DataFrame:
    df = load_jtl(jtl, warmup_s=0)
    return pd.DataFrame({
        "version": version,
        "label": df["label"].values,
        "t_rel_s": df["t_rel_s"].values,
        "t_aligne": ALIGN_BASE + pd.to_timedelta(df["t_rel_s"].values, unit="s"),
        "elapsed": df["elapsed"].values,
        "success": df["success"].values,
        "response_code": df["responseCode"].values,
        "bytes": df["bytes"].values,
        "all_threads": df["allThreads"].values,
    })


def comparison_frame(path: str) -> pd.DataFrame:
    comp = json.loads(Path(path).read_text())
    rows = []
    for label, e in comp["endpoints"].items():
        lat, err = e.get("latence", {}), e.get("erreurs", {})
        ci = lat.get("ic95_delta_p90_pct")
        rows.append({
            "endpoint": label, "verdict": e["verdict"],
            "p50_v1": lat.get("p50_v1"), "p50_v2": lat.get("p50_v2"),
            "delta_p50_pct": lat.get("delta_p50_pct"),
            "p90_v1": lat.get("p90_v1"), "p90_v2": lat.get("p90_v2"),
            "delta_p90_pct": lat.get("delta_p90_pct"),
            "ic95_p90": f"[{ci[0]} ; {ci[1]}]" if ci else None,
            "mannwhitney_p": lat.get("mannwhitney_p"),
            "errors_v1": err.get("errors_v1"), "errors_v2": err.get("errors_v2"),
            "fisher_p": err.get("fisher_p"),
        })
    return pd.DataFrame(rows)


def metrics_frame(paths: dict) -> pd.DataFrame:
    rows = []
    for version, path in paths.items():
        m = json.loads(Path(path).read_text())
        for label, v in m["endpoints"].items():
            if label == "TOTAL":
                continue
            rows.append({"endpoint": label, "version": version,
                         **{k: v[k] for k in ["samples", "error_rate_pct", "mean_ms", "p50_ms",
                                              "p90_ms", "p95_ms", "p99_ms", "throughput_rps"]}})
    return pd.DataFrame(rows)


def validation_frame(path: str) -> pd.DataFrame:
    cols = ["endpoint", "classification_ia", "classification_finale",
            "cause_ia", "cause_finale", "statut", "commentaire"]
    p = Path(path)
    if not p.exists():
        print(f"  (validation humaine absente : {path} ; panneau vide)")
        return pd.DataFrame(columns=cols)
    s = json.loads(p.read_text())
    rows = [{"endpoint": label,
             "classification_ia": e["ia"]["classification"],
             "classification_finale": e["final"]["classification"],
             "cause_ia": e["ia"]["cause_racine"],
             "cause_finale": e["final"]["cause_racine"],
             "statut": e["statut"],
             "commentaire": e.get("commentaire", "")}
            for label, e in s["conclusions"].items()]
    return pd.DataFrame(rows, columns=cols)


def main():
    parser = argparse.ArgumentParser(description="Chargement des résultats pour Grafana")
    parser.add_argument("--db", default="postgresql+psycopg2://perf:perf@localhost:5433/perf")
    parser.add_argument("--jtl-v1", default="results/v1/v1.jtl")
    parser.add_argument("--jtl-v2", default="results/v2/v2.jtl")
    parser.add_argument("--comparison", default="results/comparison.json")
    parser.add_argument("--validation", default="reports/validation_humaine_ollama_qwen2.5_3b.json")
    args = parser.parse_args()

    engine = create_engine(args.db)

    samples = pd.concat([samples_frame(args.jtl_v1, "v1"), samples_frame(args.jtl_v2, "v2")])
    samples.to_sql("samples", engine, if_exists="replace", index=False,
                   dtype={"t_aligne": types.DateTime(timezone=True)})
    with engine.begin() as conn:
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_samples ON samples (label, t_aligne)"))
    print(f"samples    : {len(samples)} lignes")

    comp = comparison_frame(args.comparison)
    comp.to_sql("comparison", engine, if_exists="replace", index=False)
    print(f"comparison : {len(comp)} lignes")

    met = metrics_frame({"v1": "results/v1/metrics.json", "v2": "results/v2/metrics.json"})
    met.to_sql("metrics", engine, if_exists="replace", index=False)
    print(f"metrics    : {len(met)} lignes")

    val = validation_frame(args.validation)
    val.to_sql("validation", engine, if_exists="replace", index=False)
    print(f"validation : {len(val)} lignes")

    print("\nDashboard : http://localhost:3001/d/perf-v1-v2")


if __name__ == "__main__":
    main()
