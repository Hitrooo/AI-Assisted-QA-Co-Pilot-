import argparse
import os
from src.requirements_analyzer import run_requirements_analysis
from src.defect_predictor import run_defect_prediction


def main():
    parser = argparse.ArgumentParser(
        prog="ai-qa-copilot",
        description="AI-Assisted QA Co-Pilot: Requirements Analyzer & Defect Triage Predictor",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # analyze-reqs
    req_cmd = subparsers.add_parser("analyze-reqs", help="Analyze user stories and export Gherkin + RTM CSV")
    req_cmd.add_argument("--stories", default="data/sample_user_stories.json", help="Path to user stories JSON")
    req_cmd.add_argument("--out", default="output", help="Output directory")

    # predict-defects
    def_cmd = subparsers.add_parser("predict-defects", help="Cluster Jira defects and generate pre-triage RCA brief")
    def_cmd.add_argument("--defects", default="data/sample_jira_defects.csv", help="Path to Jira defects CSV")
    def_cmd.add_argument("--out", default="output", help="Output directory")

    # run-all
    all_cmd = subparsers.add_parser("run-all", help="Run both Requirements Analyzer and Defect Triage Predictor")
    all_cmd.add_argument("--stories", default="data/sample_user_stories.json", help="Path to user stories JSON")
    all_cmd.add_argument("--defects", default="data/sample_jira_defects.csv", help="Path to Jira defects CSV")
    all_cmd.add_argument("--out", default="output", help="Output directory")

    args = parser.parse_args()

    if args.command in ("analyze-reqs", "run-all"):
        res = run_requirements_analysis(args.stories, args.out)
        print(f"[Requirements Analyzer] {res['summary']}")
        print(f"  -> RTM Matrix: {res['rtm_file']}")
        print(f"  -> Gherkin Features: {res['features_dir']}")

    if args.command in ("predict-defects", "run-all"):
        res = run_defect_prediction(args.defects, args.out)
        top = res["analysis"]["component_risk_ranking"][0]
        print(
            f"[Defect Predictor] Analyzed {res['analysis']['total_defects_analyzed']} Jira defects. "
            f"Top Risk Component: {top['component']} ({top['risk_tier']} - Score {top['regression_risk_score']})"
        )
        print(f"  -> Pre-Triage RCA Brief: {res['rca_brief']}")
        print(f"  -> Risk JSON Report: {res['json_report']}")


if __name__ == "__main__":
    main()
