#!/usr/bin/python
# ******************************************************************************
# *
# * (c) 2018 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:  ctp_metrics_generator.py
# *
# * Description:
# *    Generates an HTML page with established Custom Telematics Platform
# *    metrics feed from the integration pipeline. It contains:
# *        - Baseline integrated for CTP
# *        - Baseline integrated for the PD application
# *        - Testing metrics for both executions
# *
# ******************************************************************************
import codecs
import glob
import os
import sys
from datetime import datetime

from cmlib.documents.testing_overall_report import CTPTestingReportDocument
from cmlib.testing.metric_ctp import TestResultMetricCTP
from cmlib.testing.report import Report
from cmlib.util import util
from cmlib.util import sanitize
from cmlib.notification.notify import ReportNotification


try:
    buidir = os.environ['BUIDIR']
    scrdir = os.environ['SCRDIR']
    docdir = os.environ['DOCDIR']
except KeyError:
    raise BaseException("ERROR: environment not set")

# Command-line arguments
release_id = sys.argv[1]
baseline = sys.argv[2]
build_log_url = sys.argv[3]
send_to = 'Antonio.Quintero'        # CSV email addresses

# Sanitize
release_id = sanitize.sanitizeString(release_id).split('/')[0]
baseline = sanitize.sanitizeString(baseline)

# Local usage
releases = {}
release_directories = []
testing_data = {'rows': [], 'columns': [], 'data': {}}
domain = 'APP'
test_result="stable"
end_line = util.end_line
encoding = 'cp1252' if os.name == 'nt' else 'utf-8'

test_report_domain = 'test_reports_{}'.format(domain)
baseline_dir = os.path.join(docdir, release_id, baseline)
report_dir = os.path.join(baseline_dir, test_report_domain)
source_report_dir = None

# CTP/PD releases
release_directories = os.path.realpath(os.path.join(docdir, release_id))
release_directories = glob.glob(release_directories)

util.header("Starting to parse results")
with TestResultMetricCTP(release_directories, baseline, acceptance=True, only_release=True) as test_result_metrics:
    testing_data['rows'] = test_result_metrics.releases
    testing_data['columns'] = test_result_metrics.domains
    testing_data['data'] = test_result_metrics.candidates

    source_report_dir = test_result_metrics.execution_directories[0]  # Use the first match, hopefully it will have results

# Create report object which creates output
testing_report = Report(testing_data)
print(testing_report)

util.header2('Generate HTML report')
template_doc = util.find_path(util.cmlib_dir, 'generic_template.html')

testing_report_document = CTPTestingReportDocument(template_doc, testing_report, release_id, baseline, domain, source_report_dir, test_result)
testing_report_document.insert_table()
html_content = testing_report_document.html_results

util.header3("Get Banner info")
gmr_filename = testing_report_document.gmr_filename
banner_filename = testing_report_document.banner_filename
trace_files = testing_report_document.get_trace_files()
for (name, path) in trace_files:
    with codecs.open(path, "r", encoding, 'ignore') as trace_file:
        banner_text = util.get_raw_banner_from_trace(trace_file, baseline)

    if banner_text:
        print('BANNER information found in {}'.format(os.path.join(name, path)))
        print(banner_text)
        banner_text = util.remove_timestamp(banner_text)
        break   # exit on first occurrence of a banner pattern
else:
    banner_text = None

util.header3("Get GMR info")
for (name, path) in trace_files:
    with codecs.open(path, "r", encoding, 'ignore') as trace_file:
        gmr_text = util.get_raw_gmr_from_trace(trace_file)

    if gmr_text:
        print('GMR information found in {}'.format(name))
        print(gmr_text)
        gmr_text = util.remove_timestamp(gmr_text)
        break   # exit on first occurrence of a gmr pattern
else:
    gmr_text = None

util.header2('Write results')
if gmr_text:
    with open(gmr_filename, 'w+') as gmr_file:
        print('Writing gmr output to: {}'.format(gmr_filename))
        for line in gmr_text:
            gmr_file.write(line + end_line)
else:
    print('GMR not available')

if banner_text:
    with open(banner_filename, 'w+') as banner_file:
        print('Writing banner output to: {}'.format(banner_filename))
        for line in banner_text:
            banner_file.write(line + end_line)
else:
    print('Banner not available')

# Append info into the document
testing_report_document._add_gmr()
testing_report_document._add_banner()

# Save Document
filename = r'{0}_CTP_SUMMARY.html'.format(baseline)
save_to = os.path.join(docdir, release_id, baseline, filename)
report_path = testing_report_document.save_template(save_to)

#
# Emailing
#
util.header("GENERATING EMAIL")
build_user = util.email_defaults['build_user']
build_user_email = util.email_defaults['build_user_email']
subject = 'Testing overall results: {}'.format(datetime.now().strftime('%y/%m/%d'))
notification = ReportNotification(build_user, build_user_email, send_to, report_path, subject)