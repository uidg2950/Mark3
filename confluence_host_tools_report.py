#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2013-2020 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:
# *           confluence_host_tools_report.py
# *
# * Description:
# *
# *****************************************************************************
"""
import os
import re
import sys

from cmlib.confluence.query import Query as Confluence_Query
from cmlib.confluence.util import write_confluence
from cmlib.documents.fs_report import *
from cmlib.documents.qualcomm_baseline_report import HostBaselineReportDocument
from cmlib.repo.util import filter_stable_refs
from cmlib.util.util import execute_cmd, chipset_list

# Prepare environment
try:
    DOCDIR = os.environ['DOCDIR']
except KeyError:
    raise BaseException("ERROR: environment not set")


def main():
    # Parse args
    project = sys.argv[1]

    # Main execution
    releases = {}

    # Get information from project manifest
    for chipset in chipset_list:
        release_url = 'buic-scm:/p1/project/{}/release-{}'.format(project, chipset)

        util.header2('Display remote references')
        baselines = execute_cmd("git ls-remote --heads {}".format(release_url), verbose=True)

        # '14f2040225585dfdc7b3bca36882d5dd5c2797b8 refs/heads/master'
        baselines = [(None, re.split('\s+', baseline)[-1]) for baseline in baselines.splitlines()]
        baselines = list(filter(filter_stable_refs, baselines))
        baselines = [baseline[-1] for baseline in baselines]  # GOD forgive me
        releases[chipset] = baselines

    util.header2('Generate HTML report')
    template_doc = util.find_path(util.cmlib_dir, 'generic_template.html')
    report_document = HostBaselineReportDocument(template_doc, releases)
    report_document.insert_table()
    html_content = report_document.html_results

    # Save Document
    filename = 'otp_host_{0}.html'
    filename = filename.format(datetime.now().strftime('%y_%m_%d'))
    save_to = os.path.join(DOCDIR, 'host_tools', filename)
    report_document.save_template(save_to)

    #
    # Confluence connection
    #
    util.header2('Writing to confluence')
    confluence_page = 'otp-host baselines'
    write_confluence(confluence_page, html_content, parent_page='Baselines')


if __name__ == '__main__':
    main()
