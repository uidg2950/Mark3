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
# * Filename: confluence_continuous_master_update.py
# *
# * Description: Pull data from the manifest repositories and process it to
# *              generate a map of releases with its associated repositories and
# *              branches to be submitted to Jenkins jobs and Confluence pages
# ******************************************************************************
"""
import sys

from cmlib.confluence.manifest_matrix.util import write_artifactory, map_project_to_release
from cmlib.confluence.util import calculate_master_deviations, download_manifests, generate_html
from cmlib.confluence.util import get_jenkins_jobs, get_remote_live_branches, submit_single_manifest
from cmlib.django import BULK_PROJECTS_DB_URL
from cmlib.django.query import DjangoQuery
from cmlib.jenkins.job_config import JobConfigProjectEncoder
from cmlib.util import util
from cmlib.util.git import get_branches
from cmlib.jenkins import jenkins_master_job_name


def write_results(master_projects, jobs_config, manifest_dic, hooked_projects):
    """ Summarizes the execution results

    For publishing we only care about the 'master' entry. The others are duplicated purpose such as
    registering merged, created anda abandoned triggers.

    @param master_projects:
    @param jobs_config:
    @param manifest_dic:
    @param hooked_projects:
    @return:
    """

    #
    util.header2('Generate HTML report')
    confluence_page_title = 'Continuous Integration Check (master)'
    master_jobs_projects_subset = {k: v for k, v in master_projects.items() if k == 'master'}
    html_content = generate_html(master_jobs_projects_subset, confluence_page_title)

    # Now comes the interesting part: generating a map for all projects with their enabled releases
    project_association = map_project_to_release(jobs_config, manifest_dic)

    util.header2('Submit new manifest changes to gerrit')
    for branch, jenkins_hook_project in hooked_projects.items():
        # Here the product of master_job_projects needs to be linked against the jenkins definition
        jenkins_hook_project.projects = master_projects[branch].projects
        submit_single_manifest(jenkins_hook_project)

    util.header2('BULK Upload')
    with DjangoQuery(url=BULK_PROJECTS_DB_URL) as query:
        query.send_post(data=project_association, cls=JobConfigProjectEncoder)

    util.header2('Writing to confluence')
    write_artifactory(confluence_page_title, html_content)


def main():
    """ Entry Point """

    # Command line arguments
    project = sys.argv[1] if len(sys.argv) > 1 else 'otp'

    # Global variables
    branches = []                       # Development lines
    master_releases = []                # Type of master hook (master, merged, created)
    enabled_releases = []               # Releases identified in the all the hooks
    manifest_dic = dict()
    jobs_config = dict()                # Holds the job configuration
    jobs_projects = dict()              # Holds the projects contained within the Gerrit triggers
    deviations = dict()                 # Holds differences between manifest and projects
    covered = dict()                    # Jobs already covered
    hooked_projects = dict()            # Holds the job configuration for the results projects hooks
    master_projects = dict()            # Holds the sum of all hooks projects

    # Main execution
    util.header('Get Jenkins Jobs projects')
    # This calculates the entry points for our hooks
    get_jenkins_jobs(hooked_projects, master_projects, deviations, master_releases,
                     search_pattern=jenkins_master_job_name)

    # These are the sources which will feed the entry points
    get_jenkins_jobs(jobs_config, jobs_projects, deviations, enabled_releases)

    util.header('Download {} manifests'.format(project))
    otp_repo, framework_repo, hal_repo, host_repo, toolchain_repo = download_manifests()
    sub_manifests = [hal_repo, framework_repo]

    # There's a bug in here: we're not validating branch with the same name in multiple repositories
    util.header2('get all branches')
    for repo in [otp_repo, host_repo, toolchain_repo]:
        branches.extend(get_branches(repo.git_dir, remote=True))

    util.header2('Calculate deviations')
    branches = get_remote_live_branches(branches, enabled_releases)
    calculate_master_deviations(branches, sub_manifests, manifest_dic,
                                master_projects, covered, deviations)

    util.header('Write results')
    write_results(master_projects, jobs_config, manifest_dic, hooked_projects)


if __name__ == '__main__':
    main()
