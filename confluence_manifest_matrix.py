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
# * Filename:   confluence_manifest_matrix.py
# *
# * Description: Pulls the manifests and parses the information to generate a
# *              report table that can be sumibtted to Jenkins jobs and as a
# *              Confluence page.
# *
# ******************************************************************************
"""
import os
import sys
from datetime import datetime

from cmlib.confluence.util import download_manifests, write_confluence
from cmlib.documents.manifest_report import ManifestReportDocument
from cmlib.repo.manifest import Manifest
from cmlib.repo.report import Report
from cmlib.repo.util import filter_live_refs
from cmlib.repo.util import get_manifest_file
from cmlib.util import util
from cmlib.util.git import get_branches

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
    project = sys.argv[1]

    # Global variables
    remote_branches = []
    edison_releases = ['origin/otp-1.13.y', 'origin/otp-1.30.2.y', 'origin/otp-1.y', 'origin/otp-ipth-1.y']

    util.header('Download {} manifests'.format(project))
    repositories = download_manifests()

    # Get information from project manifest
    for repo in repositories:
        # There's a bug in here: we're not validating branch with the same name in multiple repositories
        util.header2('get all branches from {}'.format(repo.git_dir))
        remote_branches.extend(get_branches(repo.git_dir, remote=True))

    util.header2('get alive branches')
    all_remote_live_branches = list(filter(filter_live_refs, remote_branches))
    for remote_live_branch in all_remote_live_branches:
        print(remote_live_branch)

    for platform in ['Edison', 'Bell']:
        confluence_page_title = 'Manifest Matrix {}'.format(platform)

        util.header('Generating page for {}'.format(platform))

        # Filter based on platform
        if platform == 'Edison':
            remote_live_branches = [x for x in all_remote_live_branches if x[-1] in edison_releases]
        else:
            remote_live_branches = [x for x in all_remote_live_branches if x[-1] not in edison_releases]

        util.header3('get manifests files')
        manifest_dic = dict()
        for git_dir, project, remote_live_branch in remote_live_branches:
            branch = remote_live_branch.split('/')[-1]
            manifest_file = get_manifest_file(remote_live_branch, git_dir)

            with Manifest(manifest_file, project, branch) as manifest_obj:
                manifest_dic.update({branch: manifest_obj})

        manifest_report = Report(manifest_dic)

        util.header2('Generate HTML report')
        template_doc = util.find_path(util.cmlib_dir, 'generic_template.html')
        report_document = ManifestReportDocument(template_doc, manifest_report)
        report_document.insert_table()
        html_content = report_document.html_results

        # Save Document
        filename = 'manifest_report_{0}_{1}.html'
        filename = filename.format(platform, datetime.now().strftime('%y_%m_%d'))
        save_to = os.path.join(DOCDIR, 'manifest_report', filename)
        report_document.save_template(save_to)

        util.header2('Writing to confluence')
        write_confluence(confluence_page_title, html_content)


if __name__ == '__main__':
    main()
