#!/usr/bin/python
# ******************************************************************************
# *
# *   (c) 2013-2017 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:     testing_overall.py
# *
# *   Description:
# *
# *
# *****************************************************************************
import os
import re
import time
from statistics import mean

from cmlib.documents.document import Document
from cmlib.documents.test_report import TestDocument
from cmlib.util.util import platform_list

EMPTY = ' '

def clean_name(suite, domain, level):
    suite = suite.lower()
    domain = domain.lower()
    level = level.lower()

    suite = os.path.basename(suite)  # Remove the absolute path

    # Remote TP and platform prefix if found
    suite = re.sub('^tp_', '', suite) if suite.startswith('tp_') else suite
    for platform in platform_list:
        # Shall we exit at the first match?
        suite = re.sub('^{}_'.format(platform), '', suite) if suite.startswith(platform) else suite

    # Remove redundant information
    suite = suite.replace(domain, '')
    suite = suite.replace(level, '')

    # Remove extra '_'
    suite = suite.strip('_')
    suite = re.sub(r'([_])\1+', r'\1', suite)  # Remove duplicated '_'

    suite = suite.capitalize()
    if suite:
        suite = "({})".format(suite)

    return suite


class TestingReportDocument(Document):
    """

    """

    def __init__(self, file_template, testing_report):
        """

        :param file_template:
        :param release_id:
        :param baseline_name:
        :param title:
        """
        title = "Testing results trend"

        self.testing_report = testing_report
        self.is_odd = False
        self.html_results = ''

        Document.__init__(self, file_template, aTitle=title)

    def insert_table(self, sort_function=None):
        '''

        :return:
        '''
        # Todo create a sort function
        columns = sorted(self.testing_report.columns, key=lambda c:c[0])
        rows = self.testing_report.rows[:]
        data = self.testing_report.data

        confluence_css_style = """<ac:structured-macro ac:name="style" ac:schema-version="1" ac:macro-id="e7555e7b-caf7-483f-8b26-1264eb40ba0b"><ac:plain-text-body><![CDATA[
            .wiki-content a, .wiki-content a:link, .wiki-content a:visited, .wiki-content a:focus, .wiki-content a:hover, .wiki-content a:active {color: black;}
        ]]></ac:plain-text-body></ac:structured-macro>
        """
        html_toInsert = '''{style}
        <div class="content">
            <div class="container">
                <h2>Testing Results:</h2>
                <table>
                    <thead>
                      <tr>
                        {th_rows}
                      </tr>
                    </thead>
                    <tbody>
                        {td_rows}
                    </tbody>
                </table>
            </div>
        </div>'''

        columns.insert(0, ('Domain', 'Level'))
        th_rows = '\n'.join('<th style="color: white;">{} - {}</th>'.format(domain, level) for domain, level in columns)

        row = r'''
                    <tr class="{odd}">
                        <span style="white-space: nowrap;">{td}</span>
                    </tr>'''
        td = '<td bgcolor="{color}" style="text-align: {align};">{text}</td>'
        td_rows = ''

        for release_id in sorted(rows, reverse=True):
            is_odd = ""
            if release_id in data:
                baselines = [(baseline_name, v['updated']) for baseline_name, v in data[release_id].items()]
                if sort_function:
                    sorted_baselines = sorted(baselines, key=lambda pair: sort_function(pair[0]), reverse=True)
                else:
                    sorted_baselines = sorted(baselines, key=lambda pair: pair[1], reverse=True)

                for baseline_name, mtime in sorted_baselines:
                    modified = time.strftime("%A, %d. %B %Y %I:%M%p", time.localtime(mtime))
                    row_name = '<b>{baseline}</b><br/>[<i>{modified}</i>] '.format(modified=modified, baseline=baseline_name)

                    td_line = td.format(text=row_name, color='#f5f5f5', align='left')

                    for domain, level in columns[1:]:
                        execution_results = []
                        if domain in data[release_id][baseline_name]:
                            if level in data[release_id][baseline_name][domain]:
                                formats = []    # Holds all the execution prints
                                pre_execution_results = []  # Pre-entry for the final result (GREEN/RED)
                                for execution in data[release_id][baseline_name][domain][level]:
                                    test_success_rate = int(data[release_id][baseline_name][domain][level][execution]['test_success_rate'])
                                    pre_execution_results.append(test_success_rate)

                                    # Convert it to Alejandra's format
                                    execution_result = "FAILED" if test_success_rate < 0 else '{}%'.format(test_success_rate)

                                    # Duplicated, move to function
                                    href = data[release_id][baseline_name][domain][level][execution]['publish_address']
                                    line = '<a href="{href}"><b>{line}</b></a>'.format(href=href, line=execution_result)
                                    formats.append(line)
                                entries = '<br/>'.join(formats)

                                # Now we get the best of the executions
                                max_pre_execution_result = max(pre_execution_results)
                                execution_results.append(max_pre_execution_result)  # Store the number for mean processing
                            else:
                                # Check if we can approximate the results
                                keys = list(data[release_id][baseline_name][domain].keys())
                                suites = [key for key in keys if level.lower() in key.lower()]
                                if suites:
                                    formats = []
                                    data_suite = data[release_id][baseline_name][domain]
                                    for suite in suites:
                                        data_suite_executions = data_suite[suite]
                                        pre_execution_results = []  # Pre-entry for the final result (GREEN/RED)
                                        for execution in data_suite_executions:
                                            test_success_rate = int(data_suite_executions[execution]['test_success_rate'])
                                            pre_execution_results.append(test_success_rate)

                                            # Convert it to Alejandra's format
                                            execution_result = "FAILED" if test_success_rate < 0 else '{}%'.format(test_success_rate)

                                            suite_name = clean_name(suite, domain, level)
                                            line = '{0} {1}'.format(execution_result, suite_name)
                                            # Duplicated, move to function
                                            href = data[release_id][baseline_name][domain][suite][execution]['publish_address']
                                            # Span tag adds the property for not breaking the line wrapping
                                            line = '<span style="white-space: nowrap;"><a href="{href}"><b>{line}</b></a></span>'.format(href=href, line=line)
                                            # 'formats' get updated here so we can have every singe report
                                            formats.append(line)

                                        # Now we get the best of the executions
                                        max_pre_execution_result = max(pre_execution_results)
                                        execution_results.append(max_pre_execution_result)  # Store the number for mean processing
                                    entries = '<br/>'.join(formats)
                                else:
                                    entries = EMPTY
                        else:
                            entries = EMPTY

                        # Calculate background color
                        accepted_success_rate = 100  # util.get_success_rate(release_id)
                        if execution_results:
                            average = mean(execution_results)
                            # light green and light reds
                            color = '#66ff66' if average >= accepted_success_rate else '#ff5050'
                        else:
                            color = ''
                        td_line += td.format(text=entries, color=color, align='center')
                    # ENC: for domain, level in columns[1:]:
                    td_rows += row.format(td=td_line, odd=is_odd)
                # END: for baseline in baselines
            else:
                continue # We don't need to report the whole row
            # ENC: release_id not in data
        self.html_results = html_toInsert.format(td_rows=td_rows, th_rows=th_rows, style=confluence_css_style)

        self.insert_text(self.table_insert_point, self.html_results)


class CTPTestingReportDocument(TestingReportDocument, TestDocument):
    """

    """
    def __init__(self, file_template, testing_report, release_id, baseline, domain, source_report_dir, test_result):
        TestingReportDocument.__init__(self, file_template, testing_report)
        TestDocument.__init__(self, file_template, release_id, baseline, domain, source_report_dir, test_result)
