"""Import d'un rapport JUnit XML (pytest) dans Kiwi TCMS, avec les conclusions validées de l'IA.

Identifiants lus dans ~/.tcms.conf (section [tcms] : url, username, password).
"""
import argparse
import configparser
import json
import re
from datetime import datetime
import xml.etree.ElementTree as ET
from pathlib import Path

from tcms_api import TCMS

PRODUCT = "ShopAPI (Orebi)"


def first(items, label):
    if not items:
        raise SystemExit(f"Kiwi ne renvoie aucun élément pour : {label}")
    return items[0]


def get_or_create(rpc, model, filter_query, create_values):
    found = getattr(rpc, model).filter(filter_query)
    return found[0] if found else getattr(rpc, model).create(create_values)


def parse_junit(path):
    """Liste des cas : nom, résultat, message, propriétés jointes par pytest."""
    cases = []
    for tc in ET.parse(path).getroot().iter("testcase"):
        outcome, message = "passed", ""
        for tag in ("failure", "error", "skipped"):
            node = tc.find(tag)
            if node is not None:
                outcome = {"failure": "failed", "error": "error", "skipped": "skipped"}[tag]
                message = node.get("message", "") or (node.text or "")
        props = {p.get("name"): p.get("value") for p in tc.iter("property")}
        cases.append({"classname": tc.get("classname", ""), "name": tc.get("name", ""),
                      "outcome": outcome, "message": message.strip(), "properties": props})
    return cases


def case_summary(case):
    m = re.match(r"test_pas_de_regression\[(.+)\]", case["name"])
    if m:
        return f"Pas de régression de performance : {m.group(1)}", m.group(1)
    return f"{case['classname']}.{case['name']}", None


def kiwi_status(case):
    if case["outcome"] == "failed":
        return "FAILED"
    if case["outcome"] == "error":
        return "ERROR"
    if case["outcome"] == "skipped":
        return "BLOCKED"
    if case["properties"].get("verdict") == "REGRESSION_PROBABLE":
        return "WAIVED"
    return "PASSED"


def build_comment(case, endpoint, validation):
    lines = []
    if case["properties"]:
        lines.append("Mesures : " + " | ".join(f"{k} = {v}" for k, v in case["properties"].items()))
    if case["message"]:
        lines.append("Message du test : " + case["message"][:500])
    if endpoint and validation and endpoint in validation:
        v = validation[endpoint]
        f = v["final"]
        lines.append(f"Conclusion validée par les étudiants ({v['statut']}) : {f['classification']}, "
                     f"cause racine « {f['cause_racine']} ». {f['justification']}")
        if v["statut"] == "corrigee":
            lines.append(f"Proposition initiale de l'IA : {v['ia']['classification']}, "
                         f"cause « {v['ia']['cause_racine']} ». Motif de la correction : {v['commentaire']}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Import JUnit XML -> Kiwi TCMS")
    parser.add_argument("--junit", required=True, help="Rapport JUnit XML produit par pytest")
    parser.add_argument("--plan", required=True, help="Nom du plan de test")
    parser.add_argument("--build", required=True, help="Nom du build (une exécution de la chaîne)")
    parser.add_argument("--version", default="v2", help="Version évaluée (défaut : v2)")
    parser.add_argument("--plan-type", default="Performance", help="Type de plan Kiwi (Performance, Unit...)")
    parser.add_argument("--priority", default="P1")
    parser.add_argument("--validation", help="validation_humaine_*.json (facultatif)")
    args = parser.parse_args()

    conf = configparser.ConfigParser()
    conf.read(Path.home() / ".tcms.conf")
    base_url = conf["tcms"]["url"].replace("/xml-rpc/", "")
    rpc = TCMS().exec

    validation = None
    if args.validation:
        validation = json.loads(Path(args.validation).read_text())["conclusions"]

    # --- Référentiel : produit, version, build, plan
    classifications = rpc.Classification.filter({})
    classification = classifications[0] if classifications else rpc.Classification.create({"name": "Projets ENIS"})
    product = get_or_create(rpc, "Product", {"name": PRODUCT},
                            {"name": PRODUCT, "description": "Système sous test du sujet 11",
                             "classification": classification["id"]})
    version = get_or_create(rpc, "Version", {"product": product["id"], "value": args.version},
                            {"product": product["id"], "value": args.version})
    build = get_or_create(rpc, "Build", {"version": version["id"], "name": args.build},
                          {"version": version["id"], "name": args.build, "is_active": True})
    plan_types = rpc.PlanType.filter({"name": args.plan_type}) or rpc.PlanType.filter({})
    plan_type = first(plan_types, "PlanType")
    plan = get_or_create(rpc, "TestPlan",
                         {"name": args.plan, "product": product["id"], "product_version": version["id"]},
                         {"name": args.plan, "text": f"Plan importé depuis {args.junit}",
                          "type": plan_type["id"], "product": product["id"],
                          "product_version": version["id"], "is_active": True})

    category = first(rpc.Category.filter({"product": product["id"]}), "Category")
    priority = first(rpc.Priority.filter({"value": args.priority}), "Priority")
    case_status = first(rpc.TestCaseStatus.filter({"name": "CONFIRMED"}) or rpc.TestCaseStatus.filter({}),
                        "TestCaseStatus")
    statuses = {s["name"]: s["id"] for s in rpc.TestExecutionStatus.filter({})}
    manager = first(rpc.User.filter({"username": conf["tcms"]["username"]}), "User")

    # --- Campagne d'exécution
    run = rpc.TestRun.create({"summary": f"{args.plan} — {args.build}", "manager": manager["id"],
                              "plan": plan["id"], "build": build["id"],
                              "notes": f"Importé depuis {args.junit}"})
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    rpc.TestRun.update(run["id"], {"start_date": now})

    counts = {}
    for case in parse_junit(args.junit):
        summary, endpoint = case_summary(case)
        tc = get_or_create(rpc, "TestCase", {"summary": summary, "category__product": product["id"]},
                           {"summary": summary, "category": category["id"], "priority": priority["id"],
                            "case_status": case_status["id"], "is_automated": True,
                            "script": f"{case['classname']}::{case['name']}",
                            "text": f"Test automatisé pytest : {case['classname']}::{case['name']}"})
        rpc.TestPlan.add_case(plan["id"], tc["id"])
        added = rpc.TestRun.add_case(run["id"], tc["id"])
        executions = added if isinstance(added, list) else [added]
        status = kiwi_status(case)
        comment = build_comment(case, endpoint, validation)
        for ex in executions:
            rpc.TestExecution.update(ex["id"], {"status": statuses[status]})
            if comment:
                rpc.TestExecution.add_comment(ex["id"], comment)
        counts[status] = counts.get(status, 0) + 1
        print(f"  {status:8} {summary}")

    rpc.TestRun.update(run["id"], {"stop_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
    print(f"\nCampagne créée : {base_url}/runs/{run['id']}/")
    print(f"Bilan : {counts}")


if __name__ == "__main__":
    main()
