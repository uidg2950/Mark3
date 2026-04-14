#!/usr/bin/python
"""
# ******************************************************************************
# *
# * (c) 2013-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename: confluence_continuous_update.py
# *
# * Description: Pull data from the manifest repositories and process it to
# *              generate a map of releases with its associated repositories and
# *              branches to be submitted to Jenkins jobs and Confluence pages
# ******************************************************************************
"""
import sys

from cmlib.confluence.manifest_matrix.util import write_confluence
from cmlib.confluence.util import calculate_deviations, download_manifests, generate_html
from cmlib.confluence.util import get_jenkins_jobs, get_remote_live_branches, notify_updates
from cmlib.confluence.util import submit_manifests
from cmlib.util import util
from cmlib.util.git import get_branches
from cmlib.util.util import email_defaults


def main():
    """ Entry Point """

    # Command line arguments
    project = sys.argv[1] if len(sys.argv) > 1 else 'otp'
    send_to = sys.argv[2] if len(sys.argv) > 2 else email_defaults['reply_to']

    # Global variables
    branches = []                       # Development lines
    releases = []                       # Enabled releases
    manifest_dic = dict()
    jobs_config = dict()                # Holds the job configuration
    jobs_projects = dict()              # Holds the projects contained within the Gerrit triggers
    deviations = dict()                 # Holds differences between manifest and projects
    covered = dict()                    # Jobs already covered
    confluence_page_title = 'Continuous Integration Check'

    # Main execution
    util.header('Get Jenkins Jobs projects')
    get_jenkins_jobs(jobs_config, jobs_projects, deviations, releases)

    util.header('Download {} manifests'.format(project))
    otp_repo, framework_repo, hal_repo, host_repo, toolchain_repo = download_manifests()
    sub_manifests = [hal_repo, framework_repo]

    # There's a bug in here: we're not validating branch with the same name in multiple repositories
    util.header2('get all branches')
    for repo in [otp_repo, host_repo, toolchain_repo]:
        branches.extend(get_branches(repo.git_dir, remote=True))

    util.header2('Calculate deviations')
    branches = get_remote_live_branches(branches, releases)
    calculate_deviations(branches, sub_manifests, manifest_dic, jobs_projects, covered, deviations)

    util.header2('Submit new manifest changes to gerrit')
    submit_manifests(deviations, jobs_projects, manifest_dic, jobs_config)

    util.header2('Notify updates')
    notify_updates(deviations, send_to)

    util.header2('Generate HTML report')
    html_content = generate_html(jobs_projects, confluence_page_title)

    util.header2('Writing to confluence')
    write_confluence(confluence_page_title, html_content, jenkins_job_projects=jobs_projects)


if __name__ == '__main__':
    main()
