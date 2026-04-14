#!/usr/bin/python
"""
# ******************************************************************************
# *
# * (c) 2013-2023 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename: confluence_continuous_update_domain.py
# *
# * Description:
# *
# ******************************************************************************
"""
import importlib
import sys

from cmlib.confluence.manifest_matrix.util import write_artifactory
from cmlib.confluence.util import calculate_deviations, download_manifests
from cmlib.confluence.util import generate_html, get_jenkins_jobs, get_remote_live_branches
from cmlib.jenkins import jenkins_ci_jobs_deployment_blacklist
from cmlib.util import util
from cmlib.util.git import get_branches


def main():
    """ Entry Point """
    # Command line arguments
    project = sys.argv[1]
    domain = sys.argv[2]

    # Global variables
    remote_branches = []
    enabled_releases = []
    manifest_dic = dict()
    jenkins_job_definition = dict()     # Holds the job configuration
    jenkins_job_projects = dict()       #
    unmatched_projects = dict()         # Holds differences between manifest and projects
    covered_projects = dict()           # Jobs already covered
    jenkins_ci_jobs = []
    confluence_page_title = 'Continuous Integration Check - {}'.format(domain.upper())

    # Main execution

    util.header('Get Jenkins Jobs projects')
    get_jenkins_jobs(jenkins_job_definition, jenkins_job_projects, unmatched_projects,
                     enabled_releases, jenkins_ci_jobs,
                     blacklist=jenkins_ci_jobs_deployment_blacklist)

    util.header('Download {} manifests'.format(project))
    otp_repo, framework_repo, hal_repo, host_repo, toolchain_repo = download_manifests()
    sub_manifests = [hal_repo, framework_repo]

    # There's a bug in here: we're not validating branch with the same name in multiple repositories
    util.header2('get all branches')
    for repo in [otp_repo, host_repo, toolchain_repo]:
        remote_branches.extend(get_branches(repo.git_dir, remote=True))

    util.header2('get alive branches')
    remote_live_branches = get_remote_live_branches(remote_branches, enabled_releases)

    # Filter based on allowed releases
    calculate_deviations(remote_live_branches, sub_manifests, manifest_dic, jenkins_job_projects,
                         covered_projects, unmatched_projects)

    util.header2('Generate HTML report')

    # Calculate classes to be instantiated
    release_module = "cmlib.util.release"
    pattern = getattr(importlib.import_module(release_module), '{}_releases'.format(domain))

    jenkins_job_projects = {k: v for k, v in jenkins_job_projects.items() if pattern.match(k)}
    html_content = generate_html(jenkins_job_projects, confluence_page_title)

    util.header2('Writing to Artifactory')
    write_artifactory(confluence_page_title, html_content)


if __name__ == '__main__':
    main()
