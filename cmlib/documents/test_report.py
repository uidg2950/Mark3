#!/usr/bin/python
# *****************************************************************************
# *
# *  (c) 2016-2023 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename:     test_report.py
# *
# *  Description:  This python provides the classed needed to create a
# *                test_report document
# *
# *  Revision History:
# *
# *   CR#   Author           Date         Description of Change(s)
# *   ----  -------------    ----------   -------------------------------------
# *         A. Quintero      01/23/2015   init version
# *         A. Quintero      08/18/2015   New approach
# *         A. Quintero      11/17/2015   Updates for failed notifications
# *         A. Quintero      02/15/2016   Add filename to the errors
# *         E. Bernal        23/08/2016   Add test reference notification
# *         E. Bernal        23/03/2017   Remove sinergy report
# * TP-2842 E. Bernal        31/03/2017   Add test report jira notification
# *         C. Quintanar     23/02/2023   Add fermi banner handling
# *****************************************************************************
import os
import re
import codecs
import configparser
from os import listdir
from os.path import isfile, join
from pathlib import Path
from urllib import parse

from cmlib.util import sanitize
from cmlib.util import util
from cmlib.documents.build_report import generate_artifact_template
from cmlib.documents.document import BuildDocument
from cmlib.documents.test_case_parser import test_case_parser
from cmlib.util.release import fermi_releases

not_available = "Not Available"

class TestDocument(BuildDocument):
    """

    """

    insertion_point_body = '<!-- CM_BODY_INSERT_POINT -->'
    insertion_point_artifacts = '<!-- CM_INSERTION_ARTIFACTS -->'

    def __init__(self, file_template, release_id, baseline,
                 aDomain, source_report_dir, test_result,
                 test_success_rate=None, source_sub_dir=None):
        """

        :param file_template:
        :param release_id:
        :param baseline:
        :param aDomain:
        :param source_report_dir:
        :param test_result:
        :param test_success_rate:
        :param source_sub_dir:
        """

        self.iDomain = aDomain

        page_title = "Test Report for {0} [{1}]".format(release_id, baseline)

        BuildDocument.__init__(self, file_template, release_id, baseline, page_title)

        # To parse the results
        test_success_results = configparser.ConfigParser()
        self.is_fermi_report = True if fermi_releases.match(release_id) else False
        self.gmr_filename = 'gmr.txt'
        self.nad_banner_filename = 'NAD_banner.txt'
        self.app_banner_filename = 'APP_banner.txt'
        self.vuc_banner_filename = 'M4_banner.txt'
        self.banner_filename = 'banner.txt'
        self.banner_vuc_filename = 'banner_vuc.txt'
        self.test_success_rate_filename = 'test_success_rate.txt'
        self.failed_test_cases_filename = 'failed_test_cases.txt'
        self.test_cases_number_filename = 'test_cases_number.txt'
        self.atp_execution_rates_filename = 'atp_execution_rates.txt'

        self.iTestResult = sanitize.sanitizeString(test_result)
        if source_sub_dir:
            self.iSource_Report = source_sub_dir if os.path.exists(source_sub_dir) else None
        elif source_report_dir:
            self.iSource_Report = source_report_dir if os.path.exists(source_report_dir) else None
        else:
            self.iSource_Report = None

        if self.iSource_Report:
            self.gmr_filename = os.path.join(self.iSource_Report, self.gmr_filename)
            if self.is_fermi_report:
                self.nad_banner_filename = os.path.join(self.iSource_Report,
                                                        self.nad_banner_filename)
                self.app_banner_filename = os.path.join(self.iSource_Report,
                                                        self.app_banner_filename)
                self.vuc_banner_filename = os.path.join(self.iSource_Report,
                                                        self.vuc_banner_filename)
            else:
                self.banner_filename = os.path.join(self.iSource_Report,
                                                    self.banner_filename)
                self.banner_vuc_filename = os.path.join(self.iSource_Report,
                                                        self.banner_vuc_filename)
            self.test_success_rate_filename = os.path.join(self.iSource_Report,
                                                           self.test_success_rate_filename)
            self.failed_test_cases_filename = os.path.join(self.iSource_Report,
                                                           self.failed_test_cases_filename)
            self.test_type = os.path.basename(str(Path(source_report_dir).parents[1]))
            self.suite_type = os.path.basename(str(Path(source_report_dir).parents[0]))
            self.test_cases_number_filename = os.path.join(self.iSource_Report,
                                                           self.test_cases_number_filename)
            self.atp_execution_rates_filename = os.path.join(self.iSource_Report,
                                                             self.atp_execution_rates_filename)

            # This particular value has to be find since the TC is returning
            # a custom filename with the build as part of the filename
            self.filesystem_usage_filename = None
            try:
                walk_dir = os.path.realpath(self.iSource_Report)
                for root, subdirs, files in os.walk(walk_dir):
                    for filename in files:
                        if re.match('df_.*\.txt', filename):
                            self.filesystem_usage_filename = os.path.join(root, filename)
                    if self.filesystem_usage_filename:
                        break
            except FileNotFoundError as ex:
                print('system usage not found', ex.errno)

            merged_dir = os.path.join(self.iSource_Report, 'MergedReport_files')
            self.merged_dir = merged_dir if os.path.exists(merged_dir) else None

            usage_dir = os.path.join(self.iSource_Report, 'file_usage_stats')
            self.usage_dir = usage_dir if os.path.exists(usage_dir) else None

            traces_dir = os.path.join(self.iSource_Report, 'Traces')
            self.traces_dir = traces_dir if os.path.exists(traces_dir) else None

            test_cases = os.path.join(self.iSource_Report, 'TestCases')
            self.test_cases_dir = test_cases if os.path.exists(test_cases) else None

            procsnap = os.path.join(self.iSource_Report, 'procsnap')
            self.procsnap_dir = procsnap if os.path.exists(procsnap) else None

            performance = os.path.join(self.iSource_Report, 'performance')
            self.performance_dir = performance if os.path.exists(performance) else None

            execution_atr = os.path.join(self.iSource_Report, 'execution_attributes.txt')
            self.execution_atr = execution_atr if os.path.exists(execution_atr) else None

            try:
                test_success_results.read(self.test_success_rate_filename)
                self.iTestSuccessRate = test_success_results['Test']['TEST_SUCCESS_RATE']
                self.iTotalTestCasesCount = test_success_results['Test']['TOTAL_TEST_CASES_COUNT']
                self.iPassedTestCasesCount = test_success_results['Test']['PASSED_TEST_CASES_COUNT']
            except:
                self.iTestSuccessRate = 'NA'
                self.iTotalTestCasesCount = 'NA'
                self.iPassedTestCasesCount = 'NA'

            try:
                test_success_results.read(self.atp_execution_rates_filename)
                self.iExecutedTestCasesCount = test_success_results['Verdict']['EXECUTED_RATE']
                self.iNotExecutedTestCasesCount = test_success_results['Verdict']['NOT_EXECUTED_RATE']
                self.iPassedTestCasesCount = test_success_results['Verdict']['PASSED_TEST_CASES_COUNT']
                self.iBlockedTestCasesCount = test_success_results['Verdict']['BLOCKED_TEST_CASES_COUNT']
            except:
                self.iExecutedTestCasesCount = 'NA'
                self.iNotExecutedTestCasesCount = 'NA'
                self.iPassedTestCasesCount = 'NA'
                self.iBlockedTestCasesCount = 'NA'

        else:
            self.banner_filename = None
            self.banner_vuc_filename = None
            self.nad_banner_filename = None
            self.app_banner_filename = None
            self.vuc_banner_filename = None
            self.failed_test_cases_filename = None
            self.filesystem_usage_filename = None
            self.gmr_filename = None
            self.merged_dir = None
            self.test_cases_dir = None
            self.procsnap_dir = None
            self.performance_dir = None
            self.test_success_rate_filename = None
            self.test_type = None
            self.traces_dir = None
            self.usage_dir = None
            self.iTestSuccessRate = None
            self.iTotalTestCasesCount = None
            self.iPassedTestCasesCount = None
            self.iExecutedTestCasesCount = None
            self.iNotExecutedTestCasesCount = None
            self.iBlockedTestCasesCount = None

        self.iBgColor = '#FFFFFF' if self.iTestResult == 'stable' else '#F03333'
        self.iColor = '#000000' if self.iTestResult == 'stable' else '#FFFFFF'

    def generate_document(self, build_url):
        """

        :rtype : None
        """
        build_url = sanitize.sanitizeString(build_url)

        self.add_disclaimer()
        self._add_title()
        # self._add_filesystem_usage()
        self._add_traces()
        if self.is_fermi_report:
            self._add_fermi_banner('NAD')
            self._add_fermi_banner('APP')
            self._add_fermi_banner('VUC')
        else:
            self._add_bellwatson_banner(is_vuc=True)
            self._add_bellwatson_banner()
        self._add_gmr()
        self._add_failed_test_cases()
        self._add_body() if self.iTestResult == "stable" else None
        self._add_artifacts(build_url)
        self._remove_click_here()

    def _add_title(self):
        insertion_point = '<!-- CM_HEADER_INSERT_POINT -->'
        title_text = r"""
        <div class="content">
            <div class="container half">
                <div id="header" style="width: 90%; color: {2};background-color: {3};">
                    <div class="jenkins-img">
                        <div style="float: left;">
                            <img src="{4}" alt="Jenkins image" height="150px" />
                        </div>
                    </div>
                    <div style="float: left;  padding-left: 20px;">
                        <br />
                        <h1>{1}</h1>
                        <h1><i>Pass Rate: {test_pass_rate}%</i> ({passed_test_cases_count}/{total_test_cases_count})</h1>
                    </div>
                </div>
            </div>"""
        rage = self.images['rage'] if self.iTestResult == 'failed' else self.images['jenkins']
        title_text = title_text.format(self.docdir, self.iTitle,
                                       self.iColor, self.iBgColor, rage,
                                       test_pass_rate=self.iTestSuccessRate,
                                       passed_test_cases_count=self.iPassedTestCasesCount,
                                       total_test_cases_count=self.iTotalTestCasesCount)

        self.insert_text(insertion_point, title_text)

    def _add_body(self):
        body_text = r"""
          <div class="container half"
            <h2>MERGED REPORT:</h2>
                <ul style="list-style-type:none">
                    <li>
                        {report_img}
                    </li>
                </ul>
          </div>
    </div>"""  # This extra div closes content

        report_img = r'''<img src="{path}" class="responsive-image" />'''

        # TO DO: exception when the folder doesn't contain html files
        if self.iSource_Report:
            only_files = [f for f in listdir(self.iSource_Report) if isfile(join(self.iSource_Report, f))]

            html_file = [f for f in only_files if '.html'in f]
            html_file = html_file[0] if len(html_file) > 0 else []

            if html_file:
                # Although we check for the html page, we only send the images because Lotus...
                test_report_dir = os.path.basename(self.iSource_Report)
                # FIX ME: check file presence
                merged_report = os.path.join(self.iSource_Report, 'MergedReport_files', 'image001.png')
                merged_report = merged_report.replace(self.docdir, self.docdir)
                report_img = report_img.format(path=merged_report)
            else:
                report_img = not_available

            body_text = body_text.format(report_img=report_img)

            if report_img != not_available:
                self.insert_text(self.insertion_point_body, body_text)
            else:
                util.debug('MERGED report is not available')
        else:
            util.debug('No test report directory')

    def _add_traces(self):
        """

        :rtype : None
        """
        traces_text = r"""
        <div class="content">
            <div class="container">
                <h2>TRACE:</h2>
                    <ul style="list-style-type:none">
                            {0}
                    </ul>
            </div>
        </div>
        """

        trace_files = self.get_trace_files()

        if trace_files:
            format = r"<li><a href='{1}'>{0}</a></li>"
            to_insert = ''
            for name, path in trace_files:
                folder_name = os.path.basename(os.path.dirname(path))
                name = os.path.join(folder_name, name)
                path = path.replace(self.docdir, self.pubdir).replace('\\', '/')
                to_insert += '\n ' + format.format(name, path)
            traces_text = traces_text.format(to_insert)
        else:
            traces_text = traces_text.format(not_available)

        self.insert_text(self.insertion_point_body, traces_text)

    def _add_artifacts(self, build_url):
        """

        :rtype : None
        """
        build_url = parse.urljoin(build_url, 'consoleFull')
        test_report_url = parse.urljoin(build_url, 'testReport')

        if self.iSource_Report:
            # TO DO: exception when the folder doesn't contain xlsx files
            only_files = [f for f in listdir(self.iSource_Report) if isfile(join(self.iSource_Report, f))]

            excel_file = [f for f in only_files if '.xlsx'in f]
            if excel_file:
                excel_file = [os.path.join(self.iSource_Report, f) for f in excel_file]
                excel_file = max(excel_file)
            else:
                excel_file = not_available
        else:
            excel_file = not_available
            util.debug('No Scr_Report folder available')

        # Prepare links
        usage_dir = self.usage_dir.replace(self.docdir, self.pubdir) if self.usage_dir else not_available
        trace_dir = self.traces_dir.replace(self.docdir, self.pubdir) if self.traces_dir else not_available
        test_cases = self.test_cases_dir.replace(self.docdir, self.pubdir) if self.test_cases_dir else not_available
        procsnap = self.procsnap_dir.replace(self.docdir, self.pubdir) if self.procsnap_dir else not_available
        performance = self.performance_dir.replace(self.docdir, self.pubdir) if self.performance_dir else not_available
        excel_file = excel_file.replace(self.docdir, self.pubdir)

        artifacts_list = [
            {'title': 'BUILD LOG', 'build_ref': build_url, 'publish_ref': build_url, 'image': self.images['terminal']},
            {'title': 'TEST RESULTS', 'build_ref': test_report_url, 'publish_ref': test_report_url, 'image': self.images['clipboard']},
            {'title': 'USAGE', 'build_ref': usage_dir, 'publish_ref': usage_dir, 'image': self.images['folder']},
            {'title': 'TRACES', 'build_ref': trace_dir, 'publish_ref': trace_dir, 'image': self.images['folder']},
            {'title': 'TEST CASES', 'build_ref': test_cases, 'publish_ref': test_cases, 'image': self.images['folder']},
            {'title': 'PROCSNAP', 'build_ref': procsnap, 'publish_ref': procsnap, 'image': self.images['folder']},
            {'title': 'PERFORMANCE', 'build_ref': performance, 'publish_ref': performance, 'image': self.images['folder']},
            {'title': 'TEST REPORT', 'build_ref': excel_file, 'publish_ref': excel_file, 'image': self.images['edit']}
        ]

        # If this is a gerrit review, the review url should be the first to be printed
        # Append gerrit review if env variable is available
        try:
            gerrit_review_url = os.environ['GERRIT_CHANGE_URL']
            review = {'title': 'REVIEW', 'build_ref': gerrit_review_url, 'publish_ref': gerrit_review_url, 'image': self.images['edit']}
            artifacts_list.insert(0, review)
        except KeyError:
            pass

        # Generate source code
        artifacts_list_txt = '\n'.join(generate_artifact_template(artifact) for artifact in artifacts_list)
        artifacts_text = r"""
        <div class="content">
            <div class="container">
                <h2>ARTIFACTS GENERATED:</h2>
                <ul style="list-style-type:none; padding-inline-start: 20px !important;">
                    {artifacts_list_txt}
                </ul>
            </div>
        </div>
        """.format(artifacts_list_txt=artifacts_list_txt)
        self.insert_text(self.insertion_point_artifacts, artifacts_text)


    def _add_fermi_banner(self, device):
        """

        :rtype : None
        """
        if not device:
            return
        banner_filenames = {
            'NAD': self.nad_banner_filename,
            'APP': self.app_banner_filename,
            'VUC': self.vuc_banner_filename}
        banner_text = r'''
        <div class="content">
               <div class="container">
                    <h2>{0} BANNER:</h2>
                        <ul style="list-style-type:none;font-family: Courier New, Courier, monospace;">
                                {1}
                        </ul>
               </div>
        </div><br>
        '''
        banner_info = None
        if os.path.exists(banner_filenames[device]):
            with open(banner_filenames[device]) as banner_file:
                banner_info = banner_file.read()

        if banner_info:
            banner_info = banner_info.replace(' ', util.NBSP)
            if device == 'VUC':
                banner_info = (re.sub(r'(Platform|Program|Built)(.+?):(.+)', r'\1\2:<font color="blue">\3</font>', line) for line in banner_info.splitlines())
            else:
                banner_info = (re.sub(r'(Platform|Linux|Build)(.+?):(.+)', r'\1\2:<font color="blue">\3</font>', line) for line in banner_info.splitlines())
            banner_info = ''.join('<li>{}</li>\n'.format(banner_line) for banner_line in banner_info)
            banner_text = banner_text.format(device, banner_info)

            self.insert_text(self.insertion_point_body, banner_text)
        else:
            util.debug('No {} BANNER info available'.format(device))


    def _add_bellwatson_banner(self, is_vuc=False):
        """

        :rtype : None
        """
        banner_text = r'''
        <div class="content">
               <div class="container">
                    <h2>BANNER{0}:</h2>
                        <ul style="list-style-type:none;font-family: Courier New, Courier, monospace;">
                                {1}
                        </ul>
               </div>
        </div><br>
        '''
        if is_vuc:
            banner_info = self.get_banner_vuc_info()
            vuc_text = 'VUC '
        else:
            banner_info = self.get_banner_info()
            vuc_text = ''

        if banner_info:
            banner_info = banner_info.replace(' ', util.NBSP)
            if is_vuc:
                banner_info = (re.sub(r'(Platform|Program|Built)(.+?):(.+)', r'\1\2:<font color="blue">\3</font>', line) for line in banner_info.splitlines())
            else:
                banner_info = (re.sub(r'(Platform|Linux|Build)(.+?):(.+)', r'\1\2:<font color="blue">\3</font>', line) for line in banner_info.splitlines())
            banner_info = ''.join('<li>{}</li>\n'.format(banner_line) for banner_line in banner_info)
            if is_vuc:
                banner_text = banner_text.format(' VUC', banner_info)
            else:
                banner_text = banner_text.format('', banner_info)

            self.insert_text(self.insertion_point_body, banner_text)
        else:
            util.debug('No {}BANNER info available'.format(vuc_text))


    def _add_gmr(self):
        """

        :return:
        """
        gmr_text = r'''
        <div class="content">
               <div class="container">
                    <h2>GMR:</h2>
                        <ul style="list-style-type:none;font-family: Courier New, Courier, monospace;">
                                {0}
                        </ul>
               </div>
        </div><br>
        '''

        gmr_info = self.get_gmr_info()
        if gmr_info:
            gmr_info = gmr_info.replace(' ', util.NBSP)
            gmr_info = ''.join('<li>{}</li>\n'.format(gmr_line) for gmr_line in gmr_info.splitlines())
            gmr_text = gmr_text.format(gmr_info)

            self.insert_text(self.insertion_point_body, gmr_text)
        else:
            util.debug('No GMR info available')

    def _add_failed_test_cases(self):
        failed_test_cases_txt = r'''
         <div class="content">
               <div class="container">
                    <h2>TEST CASES WITH OPEN PRs/CRs</h2>
                        <ul style="list-style-type:none;font-family: Courier New, Courier, monospace;">
                            {0}
                        </ul>
               </div>
         </div>
         <div class="content">
               <div class="container">
                    <h2>TEST CASES WITH PRs/CRs TO BE SUBMITTED</h2>
                        <ul style="list-style-type:none;font-family: Courier New, Courier, monospace;">
                            {1}
                        </ul>
               </div>
         </div>
         <div class="content">
               <div class="container">
                    <h2>DEBUG INFO</h2>
                        <ul style="list-style-type:none;font-family: Courier New, Courier, monospace;">
                            {2}
                        </ul>
               </div>
         </div>
        '''

        failed_test_cases_info = self.get_failed_test_cases_info()

        if failed_test_cases_info:
            parser = test_case_parser()
            test_cases = parser.split_info_into_tc_objects_jira(failed_test_cases_info)
            tc_tickets_text = parser.generate_tickets_text_jira(test_cases)
            tc_steps_text = parser.generate_steps_text(test_cases)

            if tc_tickets_text and tc_steps_text:
                tc_tickets_opened = tc_tickets_text[0]
                tc_tickets_to_be_submitted = tc_tickets_text[1]
            else:
                tc_tickets_opened = ''
                tc_tickets_to_be_submitted = ''
                tc_steps_text = ''

            # wrap ticket id opened
            if tc_tickets_opened:
                tc_tickets_opened = tc_tickets_opened.replace(' ', util.NBSP)
                tc_tickets_opened = (re.sub(r'(TP-\d{1,5}:)', r'<b>\1</b>', line) for line in
                                     tc_tickets_opened.splitlines())
                tc_tickets_opened = (
                re.sub(r'(Status:)(.+)(Priority:)(.+)(Affected\&nbsp\;versions:)(.+)(Fix\&nbsp;versions:)(.+)',
                   r'\1<b>\2</b>\3<b>\4</b>\5<b>\6</b>\7<b>\8</b>', line) for line in tc_tickets_opened)
                tc_tickets_opened = ''.join('<li>{}</li>\n'.format(gmr_line) for gmr_line in tc_tickets_opened)
            else:
                tc_tickets_opened = '<li>None</li>\n'

            # wrap test case id to be submitted
            if tc_tickets_to_be_submitted:
                tc_tickets_to_be_submitted = tc_tickets_to_be_submitted.replace(' ', util.NBSP)
                tc_tickets_to_be_submitted = ''.join(
                '<li>{}</li>\n'.format(gmr_line) for gmr_line in tc_tickets_to_be_submitted.splitlines())
            else:
                tc_tickets_to_be_submitted = '<li>None</li>\n'
            # wrap in red the reason
            tc_steps_text = tc_steps_text.replace(' ', util.NBSP)
            tc_steps_text = (re.sub(r'(reason:)(.+)', r'<b>\1</b><font color="red">\2</font>', line) for line in
                             tc_steps_text.splitlines())
            tc_steps_text = ''.join('<li>{}</li>\n'.format(gmr_line) for gmr_line in tc_steps_text)

            failed_test_cases_txt = failed_test_cases_txt.format(tc_tickets_opened,
                                                                 tc_tickets_to_be_submitted,
                                                                 tc_steps_text)
            self.insert_text(self.insertion_point_body, failed_test_cases_txt)

        else:
            util.debug('No Failed TC info available')

    def _add_filesystem_usage(self):
        '''

        :return:
        '''
        usage_text = r'''
        <div class="content">
               <div class="container">
                    <h2>USAGE:</h2>
                        <ul style="list-style-type:none;font-family: Courier New, Courier, monospace;">
                                {0}
                        </ul>
               </div>
        </div>
        '''
        usage_info = self.get_filesystem_usage_info()

        if usage_info:
            usage_info = usage_info.replace(' ', util.NBSP)
            usage_info = ''.join('<li>{}</li>\n'.format(usage_line) for usage_line in usage_info.splitlines())
            usage_text = usage_text.format(usage_info)
            self.insert_text(self.insertion_point_body, usage_text)
        else:
            util.debug('No FS info available')

    def _remove_click_here(self):
        """

        :return:
        """
        sheet002_path = util.find_path(self.merged_dir, 'sheet002.html') if self.merged_dir else None

        if sheet002_path == 'NOT FOUND' or not sheet002_path:
            print('WARNING: results are not available')
            return

        print("INFO: Removing 'Link: ...' from {0}".format(sheet002_path))

        text_content = ""
        with codecs.open(sheet002_path, "r", self.encoding) as sheet002_file:
            print("Opening ", sheet002_path)
            text_content = sheet002_file.read()

        with codecs.open(sheet002_path, "w", self.encoding) as sheet002_file:
            text_content = re.sub("Click here", " ", text_content)
            text_content = re.sub("Link:", " ", text_content)
            for line in text_content.splitlines():
                sheet002_file.write(line + "\r\n")

    def get_trace_files(self):
        if self.traces_dir:
            try:
                trace_files = []
                walk_dir = os.path.realpath(self.traces_dir)
                for root, subdirs, files in os.walk(walk_dir):
                    for filename in files:
                        if filename.endswith('.txt'):
                            file_path = os.path.join(root, filename)
                            trace_files.append((filename, file_path))
                        else:
                            print('Skipping file: {}'.format(filename))
            except FileNotFoundError as ex:
                print('traces not found', ex.errno)
                trace_files = None
        else:
            trace_files = ()
        return trace_files

    def get_test_cases_files(self):
        """

        :return:
        """
        if self.test_cases_dir:
            try:
                test_case_files = []
                walk_dir = os.path.realpath(self.test_cases_dir)
                for root, subdirs, files in os.walk(walk_dir):
                    for filename in files:
                        file_path = os.path.join(root, filename)
                        test_case_files.append((filename, file_path))
                test_case_files.sort()
            except FileNotFoundError as ex:
                print('tests cases not found', ex.errno)
                test_case_files = None
        else:
            test_case_files = ()
        return test_case_files

    def save_template(self, filename=None):
        """

        :param filename:
        :return:
        """
        filename = filename if filename else r"{0}_{1}_TEST.html".format(self.baseline_name, self.suite_type)

        docdir = self.docdir
        project_dir = os.path.join(docdir, self.release_id)
        baseline_dir = os.path.join(project_dir, self.baseline_name)

        filename = os.path.join(baseline_dir, filename)
        BuildDocument.save_template(self, filename)

        return filename

    def get_banner_info(self):
        banner_filename = self.get_banner_filename()

        if banner_filename:
            with open(banner_filename) as banner_file:
                return banner_file.read()
        else:
            return None

    def get_banner_vuc_info(self):
        banner_filename = self.get_banner_vuc_filename()

        if banner_filename:
            with open(banner_filename) as banner_file:
                return banner_file.read()
        else:
            return None

    def get_gmr_info(self):
        gmr_filename = self.get_gmr_filename()

        if gmr_filename:
            with open(gmr_filename) as gmr_file:
                return gmr_file.read()
        else:
            return None

    def get_failed_test_cases_info(self):
        failed_test_cases_filename = self.get_failed_test_cases_filename()

        if failed_test_cases_filename:
            with open(failed_test_cases_filename) as failed_test_cases_file:
                return failed_test_cases_file.read()
        else:
            return None

    def get_filesystem_usage_info(self):
        '''

        :return:
        '''
        filesystem_usage_filename = self.get_filesystem_usage_filename()

        if filesystem_usage_filename:
            print('USING: {}'.format(filesystem_usage_filename))
            with open(filesystem_usage_filename) as filesystem_usage_file:
                return filesystem_usage_file.read()
        else:
            return None

    def get_gmr_filename(self):
        """

        :return:
        """
        if self.gmr_filename:
            return self.gmr_filename if os.path.exists(self.gmr_filename) else None
        else:
            return None

    def get_banner_filename(self):
        """

        :return:
        """
        if self.banner_filename:
            return self.banner_filename if os.path.exists(self.banner_filename) else None
        else:
            return None

    def get_banner_vuc_filename(self):
        """

        :return:
        """
        if self.banner_vuc_filename:
            return self.banner_vuc_filename if os.path.exists(self.banner_vuc_filename) else None
        else:
            return None

    def get_filesystem_usage_filename(self):
        """

        :return:
        """
        if self.filesystem_usage_filename:
            return self.filesystem_usage_filename if os.path.exists(self.filesystem_usage_filename) else None
        else:
            return None

    def get_test_success_rate_filename(self):
        """

        :return:
        """
        if self.test_success_rate_filename:
            return self.test_success_rate_filename if os.path.exists(self.test_success_rate_filename) else None
        else:
            return None

    def get_failed_test_cases_filename(self):
        """

        :return:
        """
        if self.failed_test_cases_filename:
            return self.failed_test_cases_filename if os.path.exists(self.failed_test_cases_filename) else None
        else:
            return None
