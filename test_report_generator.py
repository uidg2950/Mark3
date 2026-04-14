#!/usr/bin/python
# *****************************************************************************
# *
# * (c) 2016 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     test_report_generator.py
# *
# * Description:
# *
# *****************************************************************************
import os
import sys
import re

from cmlib.util import util
from cmlib.notification.notify import ReportNotification
from cmlib.documents.test_report import TestDocument

try:
    buidir = os.environ['BUIDIR']
    scrdir = os.environ['SCRDIR']
    docdir = os.environ['DOCDIR']
except KeyError:
    raise BaseException("ERROR: environment not set")

release_id = sys.argv[1]
baseline = sys.argv[2]
build_url = sys.argv[3]
test_result = sys.argv[4]
domain = sys.argv[5]
test_type = sys.argv[6]
send_to = sys.argv[7]
test_suite = sys.argv[8] if len(sys.argv) > 8 else ' '

# Local variables
allowed_sub_level_patterns = [r'\bOB\d+\b', r'\bG\d+\b']
# Parse release_id of Synergy projects
release_id = release_id.split('/')[0] if '/' in release_id else release_id
test_report_domain = 'test_reports_{}'.format(domain)

util.header("Generating document")
template_doc = util.find_path(util.cmlib_dir, 'generic_template.html')
report_dir = os.path.join(docdir, release_id, baseline, test_report_domain)

if test_type:
    report_dir = os.path.join(report_dir, test_type)
if test_suite == ' ':
    test_suite = os.listdir(report_dir)[0]  # Takes first directory found
else:
    test_suite = test_suite.replace('.xml', '')

# Returns the last token after the second underscore
short_test_suite = test_suite.split('_', 3)[-1] if test_suite.count('_') > 3 else ''
report_dir = os.path.join(report_dir, test_suite)
all_tests = [os.path.join(report_dir, d) for d in os.listdir(report_dir) if os.path.isdir(os.path.join(report_dir, d))]
root_test_dir = os.path.join(report_dir, max(all_tests, key=os.path.getmtime))  # Latest root test result directory

# Verify if latest directory contains allowed sub level to report
available_sub_level_dir = [m for m in os.listdir(root_test_dir) if os.path.isdir(os.path.join(root_test_dir, m))]
if [m for m in allowed_sub_level_patterns if re.search(m, " ".join(available_sub_level_dir))]:
    root_sub_dirs = [os.path.join(root_test_dir, _) for _ in available_sub_level_dir]
else:
    root_sub_dirs = [root_test_dir]

# Properties
for sub_dir in root_sub_dirs:
    test_report = TestDocument(template_doc, release_id, baseline, domain, root_test_dir, test_result, source_sub_dir=sub_dir)
    test_success_rate = test_report.iTestSuccessRate
    total_test_cases_count = test_report.iTotalTestCasesCount
    passed_test_cases_count = test_report.iPassedTestCasesCount

    test_report.generate_document(build_url)
    report_path = test_report.save_template()

    util.header("generating email")
    build_user = util.email_defaults['build_user']
    build_user_email = util.email_defaults['build_user_email']
    test_result_percentage = '{}%'.format(test_success_rate) if test_result == 'stable' else test_result

    subject = util.set_subject(test_report, baseline, test_result_percentage, domain, test_type, short_test_suite)
    notification = ReportNotification(build_user, build_user_email, send_to, report_path, subject)
    print(notification)
    notification.send()
    del test_report
