import json
import os
from collections import Counter, defaultdict
from typing import Dict, List, Any
from src.jira_client import load_defects_from_csv
from src.llm_enhancer import enhance_with_llm

SEVERITY_WEIGHTS = {
    "Critical": 5,
    "High": 3,
    "Medium": 2,
    "Low": 1,
}


def analyze_defects(defects: List[Dict[str, str]]) -> Dict[str, Any]:
    """
    Clusters historical Jira defects by component and root cause,
    computes regression risk scores, and ranks components for triage.
    """
    by_component = defaultdict(list)
    root_cause_counts = Counter()

    for d in defects:
        comp = d.get("component", "Unassigned")
        by_component[comp].append(d)
        root_cause_counts[d.get("root_cause_category", "Unclassified")] += 1

    component_risks = []
    for comp, items in by_component.items():
        risk_score = 0
        open_count = 0
        reopened_total = 0
        causes = Counter()

        for item in items:
            sev = item.get("severity", "Medium")
            risk_score += SEVERITY_WEIGHTS.get(sev, 1)
            reopened = int(item.get("reopened_count") or 0)
            reopened_total += reopened
            risk_score += reopened * 2
            if item.get("status", "").lower() == "open":
                open_count += 1
                risk_score += 2
            causes[item.get("root_cause_category", "Unclassified")] += 1

        tier = "HIGH" if risk_score >= 18 else ("MEDIUM" if risk_score >= 8 else "LOW")
        component_risks.append({
            "component": comp,
            "total_defects": len(items),
            "open_defects": open_count,
            "reopened_count": reopened_total,
            "regression_risk_score": risk_score,
            "risk_tier": tier,
            "top_root_cause": causes.most_common(1)[0][0] if causes else "Unknown",
        })

    component_risks.sort(key=lambda x: x["regression_risk_score"], reverse=True)

    return {
        "total_defects_analyzed": len(defects),
        "component_risk_ranking": component_risks,
        "top_root_causes": root_cause_counts.most_common(5),
    }


def build_triage_rca_brief(analysis: Dict[str, Any]) -> str:
    """Builds a concise Markdown pre-triage Root Cause Analysis (RCA) brief for sprint triage calls."""
    lines = [
        "# Pre-Triage Root Cause Analysis (RCA) & Regression Risk Brief",
        "",
        f"**Total Historical Defects Analyzed:** {analysis['total_defects_analyzed']}",
        "",
        "## Regression-Prone Component Ranking",
        "| Component | Risk Tier | Risk Score | Total Bugs | Open | Reopened | Primary Root Cause |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :--- |",
    ]
    for c in analysis["component_risk_ranking"]:
        lines.append(
            f"| {c['component']} | **{c['risk_tier']}** | {c['regression_risk_score']} | "
            f"{c['total_defects']} | {c['open_defects']} | {c['reopened_count']} | {c['top_root_cause']} |"
        )

    lines.extend([
        "",
        "## Recurring Failure Clusters",
    ])
    for cause, count in analysis["top_root_causes"]:
        lines.append(f"- **{cause}:** {count} defect(s)")

    top_comp = analysis["component_risk_ranking"][0] if analysis["component_risk_ranking"] else None
    recommendation = (
        f"Prioritize automated regression and UAT smoke coverage on **{top_comp['component']}** "
        f"(Risk Tier: {top_comp['risk_tier']}, Primary Root Cause: {top_comp['top_root_cause']}) "
        f"before the upcoming release sign-off."
        if top_comp
        else "No high-risk components detected."
    )

    enhanced_rec = enhance_with_llm(
        f"Write a 2-sentence QA triage recommendation based on: {json.dumps(analysis)}",
        recommendation,
    )

    lines.extend([
        "",
        "## Recommended Action for Triage Call",
        enhanced_rec,
        "",
    ])
    return "\n".join(lines)


def run_defect_prediction(defects_csv_path: str, output_dir: str) -> Dict[str, Any]:
    """Runs defect clustering, regression risk scoring, and writes JSON + Markdown RCA brief."""
    os.makedirs(output_dir, exist_ok=True)
    defects = load_defects_from_csv(defects_csv_path)
    analysis = analyze_defects(defects)
    brief_md = build_triage_rca_brief(analysis)

    json_path = os.path.join(output_dir, "defect_risk_report.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(analysis, f, indent=2)

    md_path = os.path.join(output_dir, "pre_triage_rca_brief.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(brief_md)

    return {
        "analysis": analysis,
        "json_report": json_path,
        "rca_brief": md_path,
    }
