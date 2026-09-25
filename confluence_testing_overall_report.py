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
# * Filename:  confluence_testing_overall_report.py
# *
# * Description:
# *
# ******************************************************************************
"""
import glob
import os
import sys

from datetime import datetime

from cmlib.confluence.util import write_confluence
from cmlib.documents.testing_overall_report import TestingReportDocument
from cmlib.testing.metric import TestResultMetric
from cmlib.testing.report import Report
from cmlib.util import util

# Prepare environment
try:
    BUIDIR = os.environ['BUIDIR']
    SCRDIR = os.environ['SCRDIR']
    DOCDIR = os.environ['DOCDIR']
except KeyError:
    raise BaseException("ERROR: environment not set")


def save_document(testing_report_document):
    """ Receives a TestReportDocument and calculates returns its save name """

    filename = 'testing_overall_report_{0}.html'.format(datetime.now().strftime('%y_%m_%d_%f'))
    save_to = os.path.join(DOCDIR, 'testing_overall', filename)
    report_path = testing_report_document.save_template(save_to)

    return report_path


def main():
    """ Entry Point """

    # Command line arguments
    longevity = sys.argv[1]      # Daily or releases
    acceptance = sys.argv[2]     # true, True, yes, Yes -> True

    # Main execution
    testing_data = {'rows': [], 'columns': [], 'data': {}}
    only_release = longevity.lower() in ['releases', 'release']
    acceptance = acceptance.lower() in ['true', 'yes']

    # OTP releases
    release_directories = os.path.realpath(os.path.join(DOCDIR, 'otp-*.y'))
    release_directories = glob.glob(release_directories)

    # VuC releases
    tvip_directories = os.path.realpath(os.path.join(DOCDIR, 'rh850'))
    release_directories.extend(glob.glob(tvip_directories))

    util.header("Starting to parse results")
    with TestResultMetric(release_directories, acceptance, only_release) as metrics:
        testing_data['rows'] = metrics.releases
        testing_data['columns'] = metrics.domains
        testing_data['data'] = metrics.candidates

    # Create report object which creates output
    testing_report = Report(testing_data)
    print(testing_report)

    util.header2('Generate HTML report')
    template_doc = util.find_path(util.cmlib_dir, 'generic_template.html')

    testing_report_document = TestingReportDocument(template_doc, testing_report)
    testing_report_document.insert_table()
    html_content = testing_report_document.html_results

    # Save Document
    save_document(testing_report_document)

    #
    # Confluence connection
    #
    util.header2('Writing to confluence')
    parent_page = 'Testing Daily Reports'
    page_name = 'Smoke and Sanity' if acceptance else 'Domain Testing'
    page_name = '{} (Releases)'.format(page_name) if only_release else page_name
    write_confluence(page_name, html_content, parent_page)


if __name__ == '__main__':
    main()
