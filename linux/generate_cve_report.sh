#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2025 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: generate_cve_report.sh
# *
# *
# *  Description: The Bash script automates the extraction and reporting of Git commits that
# *  reference CVE identifiers across multiple repositories managed by the repo tool.
# *
# *****************************************************************************

# Set output file name (HTML) and temporary file for commit logs
html_output="${1:-CVEs_parsed_by_project.html}"
baseline_name="${2:-None}"
temp_output="temp_commits.txt"

# Check if the 'repo' command is available in the current environment
if ! command -v repo &> /dev/null; then
    echo "Error: 'repo' command not found. Please ensure the repo tool is installed"
    exit 1
fi

# Run 'repo forall' to extract commits containing CVE identifiers, excluding merge commits
if ! repo forall -c "
repo_name=\"\$REPO_PATH\"
results=\$(git log --oneline --no-merges 2>/dev/null | grep -E 'CVE-[0-9]{4}-[0-9]+')
if [ -n \"\$results\" ]; then
  echo \"====\$repo_name====\"
  echo \"\$results\"
fi" | tee "$temp_output"; then
    echo "Warning: Failed to execute 'repo forall'. Please check your repo setup or permissions."
    exit 1
fi

# Check if the temporary file was successfully created
if [ ! -f "$temp_output" ]; then
    echo "Warning: Temporary file '$temp_output' was not created."
    exit 1
fi

# Run external Python script to parse commit data and generate HTML report
SCRIPT_DIR="$(dirname "$(realpath "$0")")"
PYTHON_SCRIPT="$SCRIPT_DIR/../parse_and_generate_cve_file.py"

if ! python3 "$PYTHON_SCRIPT" "$temp_output" "$html_output" "$baseline_name"; then
    echo "Error: Python script failed."
    exit 1
fi

# Remove the temporary file if it exists
if [ -f "$temp_output" ]; then
    rm "$temp_output"
fi

# Display summary of generated output files
echo "CVE data successfully parsed and saved:"
echo " - HTML file: $html_output"
