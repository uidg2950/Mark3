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
# * Filename: confluence_package_owners_matrix.py
# *
# * Description:
# *
# ******************************************************************************
"""
import importlib
import os
import sys
from datetime import datetime

from cmlib.confluence.util import write_artifactory, download_manifests
from cmlib.documents.package_owner_report import report_deviations
from cmlib.repo.manifest import Manifest
from cmlib.repo.project import Project
from cmlib.repo.report import Report
from cmlib.repo.util import filter_live_refs, get_manifest_file
from cmlib.util import util
from cmlib.util.git import get_branches

# Prepare environment
try:
    buidir = os.environ['BUIDIR']
    scrdir = os.environ['SCRDIR']
    docdir = os.environ['DOCDIR']
except KeyError:
    raise BaseException("Environment not set")


def main():
    """ Entry Point """
    # Parse args
    project = sys.argv[1]
    send_to = sys.argv[2]

    # Main execution
    remote_branches = []

    util.header('Download {} manifests'.format(project))
    otp_repo, framework_repo, hal_repo, host_repo, toolchain_repo = download_manifests()
    repositories = [otp_repo, framework_repo, hal_repo, host_repo, toolchain_repo]

    # Get information from project manifest
    for repo in repositories:
        # There's a bug in here: we're not validating branch with the same name in multiple repos
        util.header2('get all branches from {}'.format(repo.git_dir))
        remote_branches.extend(get_branches(repo.git_dir, remote=True))

    util.header3('get alive branches')
    remote_live_branches = list(filter(filter_live_refs, remote_branches))
    for remote_live_branch in remote_live_branches:
        print(remote_live_branch)

    util.header3('get manifests files')
    manifest_dic = dict()
    for git_dir, project, remote_live_branch in remote_live_branches:
        branch = remote_live_branch.split('/')[-1]
        manifest_file = get_manifest_file(remote_live_branch, git_dir)

        with Manifest(manifest_file, project, branch) as manifest_obj:
            manifest_dic.update({branch: manifest_obj})

    # Add TVIP packages
    non_manifest_packages = [
        ('p1/package/conti/conti-tvip-vuc', 'master'),
        ('p1/package/conti/conti-tvip-tools', 'master'),
        ('p1/package/qualcomm/qcom-mdm9x15-modem-efs', 'master'),
        ('p1/package/qualcomm/qcom-mdm9x28-modem-efs', 'master'),
    ]
    for name, branch in non_manifest_packages:
        manifest_project = Project(name, branch)
        manifest_dic['otp-mdm9x28-2.y'].projects.update({name: manifest_project})

    manifest_report = Report(manifest_dic)

    util.header2('Generate HTML report')

    template_doc = util.find_path(util.cmlib_dir, 'generic_template.html')
    imported_module = 'cmlib.documents.package_owner_report'
    reports = {
        'Package Owners': 'OwnerReportDocument',
        'Package Owners Groups': 'OwnerReportByGroupDocument',
    }

    for report_name, report_class in reports.items():
        # The Class to instantiate is based on the report
        report_factory = getattr(importlib.import_module(imported_module), report_class)
        report_document = report_factory(template_doc, manifest_report)
        report_document.insert_table()
        html_content = report_document.html_results

        # Save Document
        filename = '_'.join([report_name.replace('_', ' '), datetime.now().strftime('%y_%m_%d')])
        save_to = os.path.join(docdir, 'package_owners', filename + '.html')
        report_document.save_template(save_to)

        #
        # Confluence connection
        #
        util.header2('Writing to confluence')
        write_artifactory(report_name, html_content)

        # Assessment on Package Owner quality
        report_deviations(report_document, send_to)


if __name__ == '__main__':
    main()
