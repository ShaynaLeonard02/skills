#!/usr/bin/env python3

import argparse
import json
import re
import sys
from pathlib import Path


def analyze_text(text):
    revision_match = re.search(r"Checking out Revision ([0-9a-f]{7,40})", text)
    revision = revision_match.group(1) if revision_match else None

    stages = re.findall(r"\[Pipeline\] \{ \(([^)]+)\)", text)
    stages = list(dict.fromkeys(stages))

    result_match = re.search(r"Finished:\s*(SUCCESS|FAILURE|UNSTABLE|ABORTED)", text)
    result = result_match.group(1) if result_match else None

    patterns = [
        ("Python compatibility", r"unexpected keyword argument '?(capture_output|dirs_exist_ok)'?|is_relative_to", "Use Python 3.6-compatible APIs or the sdk_venv interpreter."),
        ("Missing Artifactory credential", r"Could not find credentials entry with ID '[^']+'", "Bind an Artifactory credential that exists on this Jenkins controller, such as sdk_sie."),
        ("GitHub/remote lookup failure", r"curl -x null|script returned exit code 5|Could not resolve host|curl.*FAILED", "Check GitHub reachability and credentials. A null curl proxy indicates a legacy PR-lookup path."),
        ("Step URL resolution", r"Could not resolve the step URL|Cannot resolve a branch and step|Unsupported GitHub URL format", "Check STEP_URL, remote branch names, and branch/step URL parsing."),
        ("Product clone failure", r"Cloning crif-product|clone.*failed|repository not found|fatal: repository", "Check STEP_URL repository, branch, and GitHub credentials."),
        ("Legacy PR/commit failure", r"Failed to create PR|GitHub did not return a PR|(?:git )?push.*(?:failed|denied)", "This signature is from an older pipeline revision; inspect its PR/push stage. Current runs do not commit, push, or create PRs."),
        ("Legacy NVMGeneration handoff", r"NVMGeneration|BRANCH.*comparing-crifs|REPO_NAME|PR_ID", "This marker is from an older pipeline revision; the current pipeline does not trigger NVMGeneration."),
        ("Comparison report", r"(?:CRIF .*has updates|CRIF .*isn't found|Symlink to crif .*is broken)", "Inspect crif-report.json and verify STEP_URL and Artifactory inputs. Current check-only runs report mismatches without changing CRIF or mini_crif files."),
    ]

    findings = []
    for label, pattern, recommendation in patterns:
        matches = re.findall(pattern, text, flags=re.IGNORECASE)
        if matches:
            details = matches[0]
            if isinstance(details, tuple):
                details = next((item for item in details if item), "")
            findings.append({"category": label, "match": str(details), "recommendation": recommendation})

    summary_lines = []
    if revision:
        summary_lines.append("SCM revision: " + revision)
    if stages:
        summary_lines.append("Stages: " + " -> ".join(stages))
    if result:
        summary_lines.append("Result: " + result)
    for finding in findings:
        detail = ": " + finding["match"] if finding["match"] else ""
        summary_lines.append(f"{finding['category']}{detail}. {finding['recommendation']}")

    nvm_match = re.search(r"Starting building: SDK » NVMGeneration #(\d+)", text)
    pr_match = re.search(r"pull/([0-9]+)|pull/new/([A-Za-z0-9_.-/]+)", text)

    return {
        "revision": revision,
        "stages": stages,
        "result": result,
        "nvm_generation_build": nvm_match.group(1) if nvm_match else None,
        "pr": pr_match.group(1) if pr_match and pr_match.group(1) else (pr_match.group(2) if pr_match else None),
        "findings": findings,
        "summary": "\n".join(summary_lines),
    }


def main():
    parser = argparse.ArgumentParser(description="Diagnose a CrifComparison Jenkins console log")
    parser.add_argument("log", help="Jenkins consoleText file")
    parser.add_argument("--json", action="store_true", help="Emit structured JSON")
    args = parser.parse_args()

    path = Path(args.log)
    if not path.is_file():
        print("Console log not found: " + str(path), file=sys.stderr)
        return 2

    result = analyze_text(path.read_text(errors="replace"))
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(result["summary"] or "No recognizable CRIF pipeline events found")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
