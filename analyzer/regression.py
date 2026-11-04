"""Étape 4 : détection des régressions de performance entre deux versions (JTL v1 -> v2)."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import fisher_exact, mannwhitneyu

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from analyzer.jtl_metrics import load_jtl  # noqa: E402

RULES = {
    "min_samples": 30,
    "latency_threshold_pct": 10.0,   # variation minimale de p50 ou p90
    "error_threshold_points": 1.0,   # variation minimale du taux d'erreurs (points de %)
    "alpha_strong": 0.01,            # verdict ferme
    "alpha_weak": 0.05,              # verdict "probable"
    "cliff_negligible": 0.147,       # |delta de Cliff| en dessous : effet négligeable
    "bootstrap_iterations": 2000,    # rééchantillonnages pour les intervalles de confiance
    "bootstrap_confidence": 0.95,
    "bootstrap_seed": 42,
}

PRIORITY = ["REGRESSION", "REGRESSION_PROBABLE", "NON_CONCLUANT", "INSUFFISANT",
            "AMELIORATION", "AMELIORATION_PROBABLE", "STABLE"]


def pct_change(old: float, new: float) -> float:
    return 100.0 * (new - old) / old if old else float("inf")


def cliff_magnitude(d: float) -> str:
    a = abs(d)
    if a < 0.147:
        return "negligeable"
    if a < 0.33:
        return "faible"
    if a < 0.474:
        return "moyen"
    return "fort"


def bootstrap_change_ci(e1: np.ndarray, e2: np.ndarray, q: float) -> tuple[float, float]:
    """Intervalle de confiance (bootstrap) de la variation en % du percentile q entre v1 et v2."""
    rng = np.random.default_rng(RULES["bootstrap_seed"])
    b = RULES["bootstrap_iterations"]
    s1 = e1[rng.integers(0, len(e1), size=(b, len(e1)))]
    s2 = e2[rng.integers(0, len(e2), size=(b, len(e2)))]
    q1 = np.percentile(s1, q, axis=1, method="weibull")
    q2 = np.percentile(s2, q, axis=1, method="weibull")
    changes = 100.0 * (q2 - q1) / np.where(q1 == 0, np.nan, q1)
    tail = (1 - RULES["bootstrap_confidence"]) / 2 * 100
    lo, hi = np.nanpercentile(changes, [tail, 100 - tail])
    return round(float(lo), 1), round(float(hi), 1)


def classify_latency(direction: int, visible: bool, robust: bool,
                     p: float, effect_ok: bool) -> str:
    if not visible:
        return "STABLE"
    if not robust:
        return "NON_CONCLUANT"
    base = "REGRESSION" if direction > 0 else "AMELIORATION"
    if effect_ok and p < RULES["alpha_strong"]:
        return base
    if effect_ok and p < RULES["alpha_weak"]:
        return base + "_PROBABLE"
    return "NON_CONCLUANT"


def compare_latency(e1: np.ndarray, e2: np.ndarray) -> dict:
    if len(e1) < RULES["min_samples"] or len(e2) < RULES["min_samples"]:
        return {"verdict": "INSUFFISANT"}

    p50_1, p50_2 = (float(np.percentile(x, 50, method="weibull")) for x in (e1, e2))
    p90_1, p90_2 = (float(np.percentile(x, 90, method="weibull")) for x in (e1, e2))
    d50, d90 = pct_change(p50_1, p50_2), pct_change(p90_1, p90_2)
    ci50 = bootstrap_change_ci(e1, e2, 50)
    ci90 = bootstrap_change_ci(e1, e2, 90)

    u, p = mannwhitneyu(e2, e1, alternative="two-sided")
    cliff = 2.0 * u / (len(e1) * len(e2)) - 1.0   # > 0 : v2 plus lente

    thr = RULES["latency_threshold_pct"]
    direction = 1 if cliff > 0 else -1
    if direction > 0:
        visible = max(d50, d90) >= thr                   # l'écart observé dépasse le seuil
        robust = ci50[0] >= thr or ci90[0] >= thr        # toute la fourchette dépasse le seuil
    else:
        visible = min(d50, d90) <= -thr
        robust = ci50[1] <= -thr or ci90[1] <= -thr
    effect_ok = abs(cliff) >= RULES["cliff_negligible"]

    return {
        "p50_v1": round(p50_1, 1), "p50_v2": round(p50_2, 1),
        "delta_p50_pct": round(d50, 1), "ic95_delta_p50_pct": list(ci50),
        "p90_v1": round(p90_1, 1), "p90_v2": round(p90_2, 1),
        "delta_p90_pct": round(d90, 1), "ic95_delta_p90_pct": list(ci90),
        "mannwhitney_p": float(f"{p:.3g}"),
        "cliff_delta": round(cliff, 3), "cliff_magnitude": cliff_magnitude(cliff),
        "ecart_visible": visible, "ecart_robuste": robust,
        "verdict": classify_latency(direction, visible, robust, p, effect_ok),
    }


def compare_errors(err1: int, n1: int, err2: int, n2: int) -> dict:
    r1, r2 = 100.0 * err1 / n1, 100.0 * err2 / n2
    diff = r2 - r1
    _, p = fisher_exact([[err2, n2 - err2], [err1, n1 - err1]], alternative="two-sided")
    if abs(diff) < RULES["error_threshold_points"]:
        verdict = "STABLE"
    else:
        base = "REGRESSION" if diff > 0 else "AMELIORATION"
        if p < RULES["alpha_strong"]:
            verdict = base
        elif p < RULES["alpha_weak"]:
            verdict = base + "_PROBABLE"
        else:
            verdict = "NON_CONCLUANT"
    return {
        "errors_v1": err1, "errors_v2": err2,
        "rate_v1_pct": round(r1, 2), "rate_v2_pct": round(r2, 2),
        "delta_points": round(diff, 2),
        "fisher_p": float(f"{p:.3g}"),
        "verdict": verdict,
    }


def overall(verdicts: list[str]) -> str:
    for v in PRIORITY:
        if v in verdicts:
            return v
    return "STABLE"


def compare(jtl_v1: str, jtl_v2: str, warmup: float) -> dict:
    d1, d2 = load_jtl(jtl_v1, warmup), load_jtl(jtl_v2, warmup)
    labels = sorted(set(d1["label"]) | set(d2["label"]))
    endpoints = {}
    for label in labels:
        g1, g2 = d1[d1["label"] == label], d2[d2["label"] == label]
        if g1.empty or g2.empty:
            endpoints[label] = {"verdict": "INSUFFISANT",
                                "note": "absent d'une des deux versions"}
            continue
        lat = compare_latency(g1["elapsed"].to_numpy(), g2["elapsed"].to_numpy())
        err = compare_errors(int((~g1["success"]).sum()), len(g1),
                             int((~g2["success"]).sum()), len(g2))
        endpoints[label] = {
            "samples_v1": len(g1), "samples_v2": len(g2),
            "latence": lat, "erreurs": err,
            "verdict": overall([lat["verdict"], err["verdict"]]),
        }

    summary = {}
    for e in endpoints.values():
        summary[e["verdict"]] = summary.get(e["verdict"], 0) + 1

    return {"v1": jtl_v1, "v2": jtl_v2, "warmup_s": warmup, "regles": RULES,
            "resume": summary, "endpoints": endpoints}


def print_table(result: dict) -> None:
    rows = []
    for label, e in result["endpoints"].items():
        lat, err = e.get("latence", {}), e.get("erreurs", {})
        ci90 = lat.get("ic95_delta_p90_pct")
        rows.append({
            "endpoint": label,
            "dp50%": lat.get("delta_p50_pct", "-"),
            "dp90%": lat.get("delta_p90_pct", "-"),
            "IC95 dp90%": f"[{ci90[0]} ; {ci90[1]}]" if ci90 else "-",
            "MW p": lat.get("mannwhitney_p", "-"),
            "Cliff": lat.get("cliff_delta", "-"),
            "latence": lat.get("verdict", "-"),
            "err v1>v2": f"{err.get('errors_v1', '-')} > {err.get('errors_v2', '-')}",
            "Fisher p": err.get("fisher_p", "-"),
            "erreurs": err.get("verdict", "-"),
            "VERDICT": e["verdict"],
        })
    pd.set_option("display.width", 250)
    print(pd.DataFrame(rows).to_string(index=False))
    print(f"\nRésumé : {result['resume']}")


def main():
    parser = argparse.ArgumentParser(description="Détection de régressions v1 -> v2")
    parser.add_argument("jtl_v1")
    parser.add_argument("jtl_v2")
    parser.add_argument("--warmup", type=float, default=30)
    parser.add_argument("--out", help="Fichier JSON de sortie")
    args = parser.parse_args()

    result = compare(args.jtl_v1, args.jtl_v2, args.warmup)
    print_table(result)

    if args.out:
        Path(args.out).write_text(json.dumps(result, indent=2, ensure_ascii=False))
        print(f"Comparaison enregistrée : {args.out}")

    has_regression = any(e["verdict"] == "REGRESSION" for e in result["endpoints"].values())
    sys.exit(1 if has_regression else 0)


if __name__ == "__main__":
    main()
