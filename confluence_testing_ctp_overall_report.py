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
# * Filename:  confluence_testing_ctp_overall_report.py
# *
# ******************************************************************************
"""
import os
import sys

from datetime import datetime

from cmlib.confluence.util import write_confluence
from cmlib.documents.testing_overall_report import TestingReportDocument
from cmlib.testing.metric_ctp import TestResultMetricCTP
from cmlib.testing.report import Report
from cmlib.util import util
from cmlib.util.util import sort_by_name

# Prepare environment
try:
    BUIDIR = os.environ['BUIDIR']
    SCRDIR = os.environ['SCRDIR']
    DOCDIR = os.environ['DOCDIR']
except KeyError:
    raise BaseException("ERROR: environment not set")


def save_document(testing_report_document, ctp_release):
    """ Receives a TestReportDocument and calculates returns its save name """

    filename = 'testing_ctp_overall_report_{1}_{0}.html'
    filename = filename.format(datetime.now().strftime('%y_%m_%d_%f'), ctp_release)
    save_to = os.path.join(DOCDIR, 'testing_ctp_overall', filename)
    report_path = testing_report_document.save_template(save_to)

    return report_path


def main():
    """ Entry point """
    # Command line arguments
    acceptance = sys.argv[1]     # true, True, yes, Yes -> True

    # Main execution
    acceptance = acceptance.lower() in ['true', 'yes']

    # OTP releases
    ctp_releases = ['ford-tcu-2.y', 'didi-chj-1.y', 'drt-entry-2.y']
    template_doc = util.find_path(util.cmlib_dir, 'generic_template.html')

    for ctp_release in ctp_releases:
        testing_data = {'rows': [], 'columns': [], 'data': {}}
        release_directories = [os.path.realpath(os.path.join(DOCDIR, ctp_release))]

        util.header("Starting to parse results")
        with TestResultMetricCTP(release_directories, None, acceptance, True) as metrics:
            testing_data['rows'] = metrics.releases
            testing_data['columns'] = metrics.domains
            testing_data['data'] = metrics.candidates

        # Create report object which creates output
        testing_report = Report(testing_data)
        print(testing_report)

        testing_report_document = TestingReportDocument(template_doc, testing_report)
        testing_report_document.insert_table(sort_function=sort_by_name)
        html_content = testing_report_document.html_results

        # Save Document
        save_document(testing_report_document, ctp_release)

        #
        # Confluence connection
        #
        util.header2('Writing to confluence')
        parent_page = 'CTP Testing'
        page_name = parent_page + ' ({})'.format(ctp_release)
        write_confluence(page_name, html_content, parent_page)


if __name__ == '__main__':
    main()
