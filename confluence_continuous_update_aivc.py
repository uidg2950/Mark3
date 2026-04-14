#!/usr/bin/python
"""
# ******************************************************************************
# *
# * (c) 2013-2020 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename: confluence_continuous_update_aivc.py
# *
# * Description:
# *
# ******************************************************************************
"""
import sys

from cmlib.confluence.util import calculate_deviations, download_manifests, generate_html
from cmlib.confluence.util import get_jenkins_jobs, get_remote_live_branches, submit_manifests
from cmlib.confluence.util import write_artifactory
from cmlib.util import util
from cmlib.util.git import get_branches


def main():
    """ Entry Point

    :return:
    """
    # Command line arguments
    project = sys.argv[1]

    # Global variables
    remote_branches = []
    enabled_releases = []
    manifest_dic = dict()
    jenkins_job_definition = dict()  # Holds the job configuration
    jenkins_job_projects = dict()  #
    unmatched_projects = dict()  # Holds differences between manifest and projects
    covered_projects = dict()  # Jobs already covered
    jenkins_ci_jobs = ['HTP-APP-MDM9X28-AIVC-2Y-CI', 'HTP-APP-MDM9X28-AIVC-SOP2-2Y-CI']
    confluence_page_title = 'Continuous Integration Check - AIVC'

    # Main execution

    util.header('Get Jenkins Jobs projects')
    get_jenkins_jobs(jenkins_job_definition, jenkins_job_projects, unmatched_projects, enabled_releases, jenkins_ci_jobs)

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
    calculate_deviations(remote_live_branches, sub_manifests, manifest_dic, jenkins_job_projects, covered_projects, unmatched_projects)

    util.header2('Generate HTML report')
    html_content = generate_html(jenkins_job_projects, confluence_page_title)

    util.header2('Writing to confluence')
    write_artifactory(confluence_page_title, html_content)

    util.header2('Submit new manifest changes to gerrit')
    submit_manifests(unmatched_projects, jenkins_job_projects, manifest_dic, jenkins_job_definition)


if __name__ == '__main__':
    main()
