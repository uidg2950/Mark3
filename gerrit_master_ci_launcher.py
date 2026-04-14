#!/usr/bin/python
"""
# ******************************************************************************
# *
# * (c) 2013-2017 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename: gerrit_master_ci_launcher.py
# *
# * Description: The Purpose of this script is define what CIs should be executed
# *              by each change review. Based on the information from the review,
# *              this script will let you know if there is a CI for the change or
# *              not.
# *
# ******************************************************************************
"""

import os
import sys

from cmlib.confluence.util import get_jenkins_jobs, download_manifests, \
    get_remote_live_branches
from cmlib.util import util
from cmlib.util.git import get_branches
from cmlib.confluence.util import calculate_jobs_to_trigger

##
## Environment entries
##
job_name = util.get_job_name()

# Prepare environment
try:
    BUIDIR = os.environ['BUIDIR']
    SCRDIR = os.environ['SCRDIR']
    DOCDIR = os.environ['DOCDIR']
except KeyError:
    raise BaseException("ERROR: environment not set")


def main():
    """

    :return:
    """

    # Command line arguments
    project = sys.argv[1]  # e.g. otp
    gerrit_project = sys.argv[2]  # e.g. p1/package/conti/conti-nad
    gerrit_branch = sys.argv[3]  # e.g. master

    # Global variables
    remote_branches = []
    enabled_releases = []
    manifest_dic = dict()
    jenkins_job_definition = dict()  # Holds the job configuration
    jenkins_job_projects = dict()  #
    projects_to_trigger = dict()
    jenkins_ci_jobs = []
    unmatched_projects = dict()  #

    # Main execution
    util.header('Get Jenkins Jobs projects')
    get_jenkins_jobs(jenkins_job_definition, jenkins_job_projects, unmatched_projects,
                     enabled_releases, jenkins_ci_jobs)

    util.header('Download {} manifests'.format(project))
    otp_repo, framework_repo, hal_repo, host_repo, toolchain_repo = download_manifests()
    sub_manifests = [hal_repo, framework_repo]

    # There's a bug in here: we're not validating branch with the same name in multiple repositories
    util.header2('get all branches')
    for repo in [otp_repo, host_repo, toolchain_repo]:
        remote_branches.extend(get_branches(repo.git_dir, remote=True))

    util.header2('get alive branches')
    remote_live_branches = get_remote_live_branches(remote_branches, enabled_releases)

    util.header2('Calculate jobs to trigger')
    calculate_jobs_to_trigger(remote_live_branches, sub_manifests, manifest_dic,
                              projects_to_trigger, gerrit_project, gerrit_branch,
                              jenkins_job_definition)

    util.header('Results')
    for job in projects_to_trigger:
        print("This CI will trigger job: ", job)

    util.header2('Promote to next job')
    properties_text = ''
    properties_text += 'PROJECTS_TO_TRIGGER={}\n'.format(projects_to_trigger)

    properties_filename = '{}.properties'.format(job_name)
    util.text_to_file(properties_filename, properties_text)


if __name__ == '__main__':
    main()
