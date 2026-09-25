#!/usr/bin/python
# *****************************************************************************
# *
# * (c) 2013-2016 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     test_metrics_generator.py
# *
# * Description:
# *
# *****************************************************************************
import codecs
import os
import sys
import shutil
import re
import itertools

from cmlib.util import util, encoding
from cmlib.documents.test_report import TestDocument
from cmlib.jira.query import Query

try:
    buidir = os.environ['BUIDIR']
    scrdir = os.environ['SCRDIR']
    docdir = os.environ['DOCDIR']
except KeyError:
    raise BaseException("ERROR: environment not set")


def main():
    """ Entry Point """
    # Command-line arguments
    release_id = sys.argv[1]
    baseline = sys.argv[2]
    build_url = sys.argv[3]
    test_result = sys.argv[4]
    domain = sys.argv[5]
    job_url = sys.argv[6]
    test_type = sys.argv[7] if len(sys.argv) > 7 else 'all'

    # Local usage
    end_line = util.end_line

    # Local variables
    allowed_sub_level_patterns = [r'\bOB\d+\b', r'\bG\d+\b']

    release_id = release_id.split('/')[0] if '/' in release_id else release_id
    test_report_domain = 'test_reports_{}'.format(domain)
    baseline_dir = os.path.join(docdir, release_id, baseline)
    report_dir = os.path.join(baseline_dir, test_report_domain)

    if test_type == 'all':
        if not os.path.exists(report_dir):
            exit('ERROR: No test were run before metrics')
        available_tests = next(os.walk(report_dir))[1]  # Unpack generator and get dir
        report_dir = [os.path.join(report_dir, _) for _ in available_tests]
    else:
        report_dir = [os.path.join(report_dir, test_type)]
        available_tests = [test_type]

    util.header2('Prepare Document Report')
    template_doc = util.find_path(util.cmlib_dir, 'generic_template.html')
    util.header2('Available tests')
    print(available_tests)
    for report_dir_type in report_dir:
        test_type = os.path.basename(report_dir_type)
        util.header2('[{}] - Generate tests metrics'.format(test_type))

        available_test_suites = os.listdir(report_dir_type)
        test_suites_dir = [os.path.join(report_dir_type, _) for _ in available_test_suites if os.path.isdir(
            os.path.join(report_dir_type, _))]

        for suite_dir in test_suites_dir:
            try:
                latest_dir = max([os.path.join(suite_dir, d) for d in os.listdir(suite_dir) if os.path.isdir(os.path.join(suite_dir, d))], key=os.path.getmtime)
            except ValueError:
                print('Not Found a Directory inside test suite report')
                continue
            # Verify if latest directory contains allowed sub level to report
            available_sub_level_dir = [m for m in os.listdir(latest_dir) if os.path.isdir(os.path.join(latest_dir, m))]
            if [m for m in allowed_sub_level_patterns if re.search(m, " ".join(available_sub_level_dir))]:
                latest_test_dir = [os.path.join(latest_dir, _) for _ in available_sub_level_dir]
            else:
                latest_test_dir = [latest_dir]
            # Properties
            for sub_dir in latest_test_dir:
                test_report = TestDocument(template_doc, release_id, baseline, domain, sub_dir, test_result)
                gmr_filename = test_report.gmr_filename
                banner_filename = test_report.banner_filename
                banner_vuc_filename = test_report.banner_vuc_filename
                test_success_filename = test_report.test_success_rate_filename
                failed_test_cases_filename = test_report.failed_test_cases_filename
                test_cases_number_filename = test_report.test_cases_number_filename
                atp_execution_rates_filename = test_report.atp_execution_rates_filename

                # Calculated properties
                trace_files = test_report.get_trace_files()
                test_case_files = test_report.get_test_cases_files()

                failed_test_cases = []
                completed_test_cases_files = []
                blocked_test_cases_count = 0
                failed_test_cases_count = 0
                passed_test_cases_count = 0
                completed_test_cases_count = 0
                total_test_cases_count = 0
                test_success_rate = 0

                util.header2('Traces Found')
                for (name, path) in trace_files:
                    print(name)
                else:
                    for (name, path) in test_case_files:
                        with codecs.open(path, 'r', encoding, 'ignore') as test_case_file:
                            if util.is_completed_test_case(test_case_file):
                                completed_test_cases_files.append((name, path))

                        if not os.path.exists(test_cases_number_filename):
                            total_test_cases_count += 1

                if os.path.exists(test_cases_number_filename):
                    with codecs.open(test_cases_number_filename, 'r', encoding, 'ignore') as test_cases_number_file:
                        total_test_cases_count = int(test_cases_number_file.read())

                util.header3("Get Banner info")
                for (name, path) in trace_files:
                    with codecs.open(path, 'r', encoding, 'ignore') as trace_file:
                        banner_text = util.get_raw_banner_from_trace(trace_file, domain)

                    if banner_text:
                        print('BANNER information found in {}'.format(os.path.join(name, path)))
                        print('\n'.join(banner_text))
                        break   # exit on first occurrence of a banner pattern
                else:
                    banner_text = None
                    print('Banner info not found')

                util.header3("Get Vuc Banner info")
                for (name, path) in trace_files:
                    with codecs.open(path, "r", encoding, 'ignore') as trace_file:
                        banner_vuc_text = util.get_raw_banner_from_trace(trace_file, domain='TVIP')

                    if banner_vuc_text:
                        print('BANNER VUC information found in {}'.format(name))
                        print('\n'.join(banner_vuc_text))
                        break   # exit on first occurrence of a banner pattern
                else:
                    banner_vuc_text = None
                    print('VuC Banner not found')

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

                util.header3("Get Failed TC")
                for (name, path) in completed_test_cases_files:
                    with codecs.open(path, "r", encoding, 'ignore') as test_case_file:
                        failed_steps_from_test_case = util.get_failed_steps_from_test_case(test_case_file)

                    if failed_steps_from_test_case:
                        failed_test_cases_count += 1
                        case_id = failed_steps_from_test_case['id']
                        count = len(failed_steps_from_test_case['steps'])
                        print('Failed test_case found: {} with [{}] failed steps'.format(case_id, count))
                        failed_test_cases.append(failed_steps_from_test_case)
                else:
                    failed_steps_from_test_case = None

                util.header2('Success rate')
                if test_report.iExecutedTestCasesCount and test_report.iPassedTestCasesCount and \
                        test_report.iBlockedTestCasesCount:
                    completed_test_cases_count = int(test_report.iExecutedTestCasesCount)
                    if completed_test_cases_count > 0:  # If execution is aborted "completed_test_cases_count" value is set to -1
                        passed_test_cases_count = int(test_report.iPassedTestCasesCount)
                        blocked_test_cases_count = int(test_report.iBlockedTestCasesCount)
                        if blocked_test_cases_count > 0 and (completed_test_cases_count-blocked_test_cases_count) > 0:  # If execution is aborted "blocked_test_cases_count" value is set to -1
                            test_success_rate = int(passed_test_cases_count / (completed_test_cases_count-blocked_test_cases_count) * 100)  # Blocked as considered as passed
                        else:
                            test_success_rate = int(passed_test_cases_count / completed_test_cases_count * 100)
                    else:
                        test_success_rate = 0  # If execution is aborted success rate should be set to 0, no matter how many TCs were executed
                else:
                    test_success_rate = 0  # Assume Execution is aborted if no TC execution information was available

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

                if banner_vuc_text:
                    with open(banner_vuc_filename, 'w+') as banner_vuc_file:
                        print('Writing banner output to: {}'.format(banner_vuc_filename))
                        for line in banner_vuc_text:
                            banner_vuc_file.write(line + end_line)
                else:
                    print('Banner VUC not available')

                if failed_test_cases:
                    jira_querier = Query()
                    release_1y_pattern = re.compile(r'otp.*-1.*y')
                    sw_variant = 'EDISON' if re.search(release_1y_pattern, release_id) else 'BELL'

                    with open(failed_test_cases_filename, 'w+') as failed_test_cases_file:
                        for failed_test_case in failed_test_cases:
                            test_case_id = failed_test_case['id']
                            test_case_name = failed_test_case['name']
                            test_case_steps = failed_test_case['steps']
                            case_output = r'[{}] {}'.format(test_case_id, test_case_name)
                            failed_test_cases_file.write(case_output + end_line)
                            if jira_querier.client:
                                jira_tickets = jira_querier.get_pr_by_affected_testcase(test_case_id, sw_variant)

                                if jira_tickets:
                                    for pr_ticket in jira_tickets:
                                        id = pr_ticket.get_number()
                                        status = pr_ticket.get_status()
                                        priority = pr_ticket.get_priority()
                                        affected_versions = []
                                        fix_versions = []
                                        summary = pr_ticket.get_summary()

                                        for each_av, each_fv in itertools.zip_longest(pr_ticket.get_affects_versions(),
                                                                                      pr_ticket.get_fix_versions()):
                                            if each_av:
                                                affected_versions.append(each_av)
                                            if each_fv:
                                                fix_versions.append(each_fv)

                                        pr_output = util.pr_output_metrics_jira.format(id, status, priority,
                                                                                       ', '.join(affected_versions),
                                                                                       ', '.join(fix_versions), summary)
                                        failed_test_cases_file.write(pr_output + end_line)

                                else:
                                    failed_test_cases_file.write(
                                        r'PR not found/related to this test case ID as test reference' + end_line)
                            else:
                                print("Failed connection with JIRA, could not fetch JIRA ticket information")
                                failed_test_cases_file.write(
                                    r'PR Info for this test case ID could not be fetched at this time' + end_line)

                            for test_step in test_case_steps:
                                step_number = test_step['step']
                                step_fct = test_step['fct']
                                step_reason = test_step['reason']
                                step_description = test_step['description']

                                step_output = util.step_output.format(step_number, step_fct, step_description, step_reason)
                                failed_test_cases_file.write(step_output + end_line)

                    print('Writing failed_test_cases output to: {}'.format(failed_test_cases_filename))

                else:
                    print('failed_test_cases not found, great right?')

                print('Writing test success rate output to: {}'.format(test_success_filename))
                with open(test_success_filename, 'w') as test_success_file:
                    test_success_file.write('[Test]' + end_line)
                    test_success_file.write('TEST_SUCCESS_RATE={}'.format(test_success_rate) + end_line)
                    test_success_file.write('TOTAL_TEST_CASES_COUNT={}'.format(completed_test_cases_count) + end_line)
                    test_success_file.write('PASSED_TEST_CASES_COUNT={}'.format(passed_test_cases_count) + end_line)
                    test_success_file.write('BLOCKED_TEST_CASES_COUNT={}'.format(blocked_test_cases_count) + end_line)
                    test_success_file.write('TEST_LOG_URL={}'.format(job_url) + end_line)

                # Open to verify
                with codecs.open(test_success_filename, 'r', encoding, 'ignore') as test_success_file:
                    print(test_success_file.read())

                util.header3('PROMOTE TEST_SUCCESS_RATE')
                job_name = util.get_job_name()
                try:
                    workspace = os.environ['WORKSPACE']
                except KeyError:
                    workspace = os.getcwd()

                try:
                    test_success_filename_workspace = shutil.copy(test_success_filename, workspace)
                    print('file copied to: {}'.format(test_success_filename_workspace))

                    job_dir = os.path.dirname(job_name)
                    if job_dir and not os.path.exists(job_dir):
                        os.makedirs(job_dir)

                    shutil.move(test_success_filename_workspace, '{}.properties'.format(job_name))
                    print('renaming file to {}.properties'.format(job_name))
                except shutil.SameFileError:
                    print('Not copying as files are the same')

if __name__ == '__main__':
    main()
