#!/usr/bin/env python3
# *****************************************************************************
# *
# *  (c) 2025 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: parse_and_generate_cve_file.py
# *
# *
# *  Description: This script processes a temporary file containing Git commit logs to extract CVE
# *  identifiers, commit hashes, and associated ticket IDs (e.g., JIRA). It organizes the data by
# *  project and generates a styled HTML report. The output is a readable HTML summary of
# *  CVE-related commits grouped by project.
# *
# *****************************************************************************

# Run Python script to parse commit data and generate HTML report
import re, sys
from pathlib import Path

def main(temp_file, html_output, baseline_name="None"):
    projects = {}
    current_project = None

    try:
        temp_path = Path(temp_file)
        if not temp_path.exists():
            raise FileNotFoundError(f"The temporary file was not found: {temp_path}")

        with temp_path.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line.startswith("===="):
                    current_project = line.strip("=")
                    projects[current_project] = []
                elif current_project:
                    cve_matches = re.findall(r"(CVE-[0-9]{4}-[0-9]+)", line)
                    jira_matches = re.findall(r"\b(?!CVE-)[A-Z][A-Z0-9]+-\d+\b", line)
                    commit_hash = line.split()[0] if line else "-"
                    for cve in cve_matches:
                        is_revert = "revert" in line.lower()
                        ticket = jira_matches[0] if jira_matches else "-"
                        if is_revert:
                            ticket = f"Revert:{ticket}" if ticket != "-" else "Revert"
                        projects[current_project].append({
                            "cve": cve,
                            "commit": commit_hash,
                            "ticket": ticket
                        })

        # Generate HTML
        html = [
            "<!DOCTYPE html>",
            "<html>",
            "<head>",
            "<meta charset='UTF-8'>",
            "<title>CVEs data collection</title>",
            "<style>",
            "body { font-family: Arial, sans-serif; margin: 20px; }",
            "h2 { color: #2F4F4F; }",
            "table { border-collapse: collapse; width: 100%; margin-bottom: 40px; }",
            "th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }",
            "th { background-color: #f2f2f2; }",
            "tr:nth-child(even) { background-color: #f9f9f9; }",
            "</style>",
            "</head>",
            "<body>",
            f"<h1>Build version: {baseline_name}</h1>"
        ]

        for project, entries in projects.items():
            html.append(f"<h2>{project}</h2>")
            html.append("<table><tr><th>CVE</th><th>Commit</th><th>Ticket</th></tr>")
            for entry in entries:
                html.append(f"<tr><td>{entry['cve']}</td><td>{entry['commit']}</td><td>{entry['ticket']}</td></tr>")
            html.append("</table>")

        html.append("</body></html>")

        with open(html_output, "w", encoding="utf-8") as f:
            f.write("\n".join(html))

    except Exception as e:
        print(f"Python script warning: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: parse_and_generate_cve_file.py <temp_file> <html_output> [baseline_name]")
        sys.exit(1)

    temp_file = sys.argv[1]
    html_output = sys.argv[2]
    baseline_name = sys.argv[3] if len(sys.argv) > 3 else "None"

    main(temp_file, html_output, baseline_name)

