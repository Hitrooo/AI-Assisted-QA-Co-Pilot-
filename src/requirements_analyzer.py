import csv
import json
import os
import re
from typing import Dict, List, Any
from src.llm_enhancer import enhance_with_llm

AMBIGUOUS_TERMS = [
    "fast",
    "quick",
    "user-friendly",
    "seamless",
    "etc",
    "as needed",
    "appropriate",
    "robust",
]


def analyze_story(story: Dict[str, Any]) -> Dict[str, Any]:
    """Analyzes a single Agile user story for requirement gaps, ambiguities, and test scenarios."""
    story_id = story.get("id", "REQ-UNKNOWN")
    title = story.get("title", "")
    module = story.get("module", "General")
    description = story.get("description", "")
    criteria = story.get("acceptance_criteria") or []

    findings = []
    if len(criteria) == 0:
        findings.append("CRITICAL: Missing Acceptance Criteria — story is not ready for sprint QA.")
    elif len(criteria) < 2:
        findings.append("WARNING: Sparse Acceptance Criteria (only 1 item) — negative and boundary flows likely uncovered.")

    text_blob = f"{title} {description} {' '.join(criteria)}".lower()
    found_ambiguous = [t for t in AMBIGUOUS_TERMS if re.search(rf"\b{re.escape(t)}\b", text_blob)]
    if found_ambiguous:
        findings.append(f"AMBIGUITY: Non-testable wording detected ({', '.join(found_ambiguous)}). Define measurable thresholds.")

    if not any(word in text_blob for word in ["error", "invalid", "fail", "reject", "unauthorized", "breach"]):
        findings.append("GAP: No negative/error-handling criteria specified.")

    # Generate structured test scenarios (Positive, Negative, Edge/Boundary)
    scenarios = [
        {
            "tc_id": f"TC-{story_id}-01",
            "type": "Positive",
            "title": f"Verify happy-path workflow for {title}",
            "given": f"an authenticated user with valid permissions in {module}",
            "when": f"the user completes the primary flow for '{title}'",
            "then": "the system persists the record and confirms success without errors",
        },
        {
            "tc_id": f"TC-{story_id}-02",
            "type": "Negative",
            "title": f"Verify validation error handling for {title}",
            "given": f"an authenticated user in {module}",
            "when": "mandatory fields are omitted or invalid boundary values are submitted",
            "then": "the system blocks submission and displays a clear validation message",
        },
        {
            "tc_id": f"TC-{story_id}-03",
            "type": "Edge/Security",
            "title": f"Verify unauthorized role & retry idempotency for {title}",
            "given": f"a user lacking required security role or encountering a duplicate request in {module}",
            "when": "the action is triggered",
            "then": "unauthorized access is denied and duplicate records are prevented",
        },
    ]

    readiness_score = max(0, 100 - (len(findings) * 25))
    return {
        "story_id": story_id,
        "title": title,
        "module": module,
        "readiness_score": readiness_score,
        "findings": findings if findings else ["READY: Acceptance criteria and testability checks passed."],
        "scenarios": scenarios,
    }


def generate_gherkin_feature(analysis: Dict[str, Any]) -> str:
    """Renders a Gherkin .feature file for an analyzed user story."""
    lines = [
        f"@{analysis['story_id']} @{analysis['module'].replace(' ', '_')}",
        f"Feature: {analysis['title']}",
        f"  Requirement ID: {analysis['story_id']}",
        f"  QA Readiness Score: {analysis['readiness_score']}/100",
        "",
    ]
    for sc in analysis["scenarios"]:
        lines.extend([
            f"  @{sc['type'].lower().replace('/', '_')} @{sc['tc_id']}",
            f"  Scenario: {sc['title']}",
            f"    Given {sc['given']}",
            f"    When {sc['when']}",
            f"    Then {sc['then']}",
            "",
        ])
    return "\n".join(lines)


def run_requirements_analysis(stories_path: str, output_dir: str) -> Dict[str, Any]:
    """Runs full requirements analysis, exporting Gherkin features, RTM CSV, and JSON report."""
    os.makedirs(output_dir, exist_ok=True)
    features_dir = os.path.join(output_dir, "features")
    os.makedirs(features_dir, exist_ok=True)

    with open(stories_path, "r", encoding="utf-8") as f:
        stories = json.load(f)

    results = [analyze_story(s) for s in stories]

    # Export Gherkin .feature files
    for res in results:
        feature_text = generate_gherkin_feature(res)
        feature_path = os.path.join(features_dir, f"{res['story_id']}.feature")
        with open(feature_path, "w", encoding="utf-8") as f:
            f.write(feature_text)

    # Export Requirement Traceability Matrix (RTM) CSV
    rtm_path = os.path.join(output_dir, "rtm_matrix.csv")
    with open(rtm_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Requirement_ID", "Module", "Test_Case_ID", "Test_Type", "Scenario_Title", "Readiness_Score"])
        for res in results:
            for sc in res["scenarios"]:
                writer.writerow([
                    res["story_id"],
                    res["module"],
                    sc["tc_id"],
                    sc["type"],
                    sc["title"],
                    res["readiness_score"],
                ])

    summary_note = enhance_with_llm(
        f"Summarize QA readiness for these stories: {json.dumps(results)}",
        f"Analyzed {len(results)} Agile user stories. Exported {sum(len(r['scenarios']) for r in results)} Gherkin scenarios and RTM mappings.",
    )

    report = {
        "summary": summary_note,
        "stories_analyzed": len(results),
        "rtm_file": rtm_path,
        "features_dir": features_dir,
        "results": results,
    }
    report_path = os.path.join(output_dir, "requirements_analysis_report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    return report
