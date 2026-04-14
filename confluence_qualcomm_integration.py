#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2013-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:
# *           confluence_qualcomm_integration.py
# *
# * Description:
# *
# *****************************************************************************
"""
import os
import re
import sys
from datetime import datetime

from cmlib.confluence.util import write_artifactory
from cmlib.documents.qualcomm_baseline_report import QualcommBaselineReportDocument
from cmlib.repo.util import filter_stable_refs, filter_per_release
from cmlib.util import util
from cmlib.util.util import execute_cmd, release_to_chipset, is_release_lfs
from cmlib.util.release import fermi_releases

try:
    BUIDIR = os.environ['BUIDIR']
    SCRDIR = os.environ['SCRDIR']
    DOCDIR = os.environ['DOCDIR']
except KeyError:
    raise BaseException("Environment not set")

COLUMN = [
    'OTP_VERSION',
    'OTP_HOST_VERSION',
    'OTP_TOOLCHAIN_VERSION',
    'QCOM_METABUILD_STRING',
    'LINUX_VERSION',
    'LINUX_KERNEL_VERSION',
    # 'API_HAL_VERSION',
    # 'API_FW_VERSION',
    'CREATED',
]


def main():
    """

    :return:
    """
    # Command-Line arguments
    project = sys.argv[1]

    # Main execution
    releases = {}
    include_devel = True

    # Get information from project manifest
    for release_id, chipset in release_to_chipset.items():
        release_url = 'buic-scm:/p1/project/{}/release-{}'.format(project, chipset)
        if is_release_lfs(chipset):
            release_url += "-lfs"

        util.header2('Display remote references')
        baselines = execute_cmd("git ls-remote --heads {}".format(release_url), verbose=True)

        # '14f2040225585dfdc7b3bca36882d5dd5c2797b8 refs/heads/master'
        baselines = baselines.replace(r'refs/heads/', '')
        baselines = [(None, re.split(r'\s+', baseline)[-1]) for baseline in baselines.splitlines()]
        baselines = list(filter(filter_stable_refs, baselines))

        # Filter based on release id. We now generate one page per release instead of chipset
        baselines = [b for b in baselines if filter_per_release(b, release_id, include_devel)]

        # Remove the first element of the tuple
        releases[release_id] = [baseline for _, baseline in baselines]

    template_doc = util.find_path(util.cmlib_dir, 'generic_template.html')

    for release, baselines in releases.items():
        util.header2('Generate HTML report')
        col = COLUMN[:]

        # Only FERMI uses the SDK
        if fermi_releases.match(release):
            col = col + ['TELUX_VERSION']

        if 'imx' in release:
            col = col + ['QCOM_EAP_VERSION', 'M4_DEMO_IMAGE']
            col = col + ['SCFW_VERSION', 'SECO_VERSION']
        else:
            col = col + ['QCOM_BOOT_VERSION', 'NAD_CAS_MODEM_STRING', 'NAD_SVN_VERSION']

        report_document = QualcommBaselineReportDocument(template_doc, {release: baselines}, col)

        # Save mongoDB information
        util.header2('Insert MongoDB record')
        report_document.save_mongo()

        # Save Document
        report_document.insert_table()
        filename = 'qualcomm_baselines_{releases}_{0}.html'
        filename = filename.format(datetime.now().strftime('%y_%m_%d'), releases=release)
        save_to = os.path.join(DOCDIR, 'qualcomm_baselines', filename)
        report_document.save_template(save_to)

        #
        # Confluence connection
        #
        util.header2('Writing to confluence')
        html_content = report_document.html_results
        confluence_page = 'Qualcomm Baseline Information ({})'.format(release)
        write_artifactory(confluence_page, html_content)


if __name__ == '__main__':
    main()
