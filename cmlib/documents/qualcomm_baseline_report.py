#!/usr/bin/python
"""
# *****************************************************************************
# *
# *  (c) 2016-2020 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: qualcomm_baseline_report.py
# *
# *  Description:
# *
# ******************************************************************************
"""
import os
import re
from datetime import datetime

from cmlib.documents.document import Document
from cmlib.util import util
from cmlib.util.date import sort_older_timestamp
from cmlib.util.util import load_properties, confluence_css_style


class BaselineReportDocument(Document):
    """ Holds the prototype for build information """

    def __init__(self, file_template, baselines_data, title, columns):
        """

        :param file_template:
        :param baselines_data:
        :param title:
        :param columns:
        """
        self.baselines_data = baselines_data
        self.chipset = [_ for _ in baselines_data].pop()    # extract the first and only key
        self.is_odd = False
        self.baseline_dictionary = {}
        self.columns = columns

        Document.__init__(self, file_template, title)

        # Fill the details
        self.initialize_data()

    def initialize_data(self, include_not_promoted=False):
        """" Based on the baseline dictionary and columns search for the columns and fill the data """
        # The idea was to display multiple chipsets per page
        for chipset, baselines in sorted(self.baselines_data.items(), reverse=True):
            for baseline in baselines:
                releases_directories = []

                baseline_dir = None
                baseline = baseline.split('/')[-1]  # Remove extra dashes

                for _ in self.baselines_data.keys():
                    releases_directories.append(os.path.realpath(os.path.join(util.DOCDIR, _)))

                for release_dir in releases_directories:
                    release = os.path.basename(release_dir)
                    tail_pattern = r'(?:devel-)?\1*' if include_not_promoted else r'\1*'
                    release_pattern = re.sub(r'((?:\d+\.)+)y$', tail_pattern, release)
                    if re.match(release_pattern, baseline):
                        baseline_dir = os.path.join(release_dir, baseline)

                if baseline_dir:
                    timestamp_verbose = None
                    # FIXME: I'm adding the ctime property till we put it directly into the file
                    if os.path.exists(baseline_dir):
                        timestamp = sort_older_timestamp(baseline_dir)
                        timestamp_verbose = datetime.fromtimestamp(timestamp).strftime('%c')

                    # FIXME: check performance against HTTP requests :D
                    otp_versions_file = os.path.join(baseline_dir, 'otp_versions.txt')
                    if os.path.exists(otp_versions_file):
                        properties = load_properties(otp_versions_file)

                        if timestamp_verbose:
                            properties['TIMESTAMP'] = timestamp
                            properties['CREATED'] = timestamp_verbose
                        self.baseline_dictionary.update({baseline: properties})
                    else:
                        print('No otp_versions_file available for: ', baseline)
                else:
                    print('No baseline_dir available for: ', baseline)
            # for baseline in baselines
        # for chipset, baselines

    def insert_table(self):
        """

        :return:
        """
        columns = self.columns

        html_template = '''<div style="width: 100.0%;padding-top: 10.0px;">
            {}
        </div>'''
        html_table = '''
            <h4>{title} for {chipset}</h4>
            {style}
            <table>
                <thead>
                  <tr>
                    {th_rows}
                  </tr>
                </thead>
                <tbody>
                    {td_rows}
                </tbody>
            </table>'''

        th_rows = '\n'.join('<th style="color: white;">{}</th>'.format(c.replace('_', ' ')) for c in columns)

        row = r'''
            <tr{odd}>
                {td}
            </tr>'''
        td = '<td><span style="white-space: nowrap;">{}</span></td>'
        tables = ''

        # The document creation needs to happen in two stages so the dates can be calculated before
        td_rows = ''
        for baseline, baseline_properties in sorted(self.baseline_dictionary.items(), key=lambda t: t[-1]['TIMESTAMP'], reverse=True):
            td_line = ''
            host_complete = True  # Check if host is applicable

            is_odd = self.switch_odd()

            for column in columns:
                try:
                    cell = baseline_properties[column]
                except KeyError:
                    cell = 'NA'
                    # Do not append lines if host version is not available
                    if isinstance(self, HostBaselineReportDocument) and column == 'OTP_HOST_VERSION':
                        host_complete = False
                td_line += td.format(cell)

            if host_complete:
                td_rows += row.format(td=td_line, odd=is_odd)

        tables += html_table.format(title=self.iTitle, chipset=self.chipset, td_rows=td_rows, th_rows=th_rows, style=confluence_css_style)
        self.html_results = html_template.format(tables)
        self.insert_text(self.table_insert_point, self.html_results)

    def switch_odd(self) -> str:
        '''

        :return:
        '''
        is_odd = ' class="odd"' if self.is_odd else ""
        self.is_odd = not self.is_odd
        return is_odd


class QualcommBaselineReportDocument(BaselineReportDocument):
    """ Holds the Prototype for a Baseline report """

    def __init__(self, file_template, baselines_data, columns):
        """

        :param file_template:
        :param baselines_data:
        :param columns:
        """
        title = "Baselines Report"
        super(QualcommBaselineReportDocument, self).__init__(file_template, baselines_data, title, columns)

        # Load the information

    def save_mongo(self):
        from pymongo import MongoClient
        from cmlib.util.util import mongo_server

        # Initialize
        client = MongoClient(mongo_server)

        # Sanitize DB name
        db_name = self.iTitle.lower()
        db_name = db_name.replace(' ', '_')
        db = client[db_name]

        print('Current collections')
        print(db.list_collection_names())
        collection = db[self.chipset]

        # Insert
        for baseline, fields in self.baseline_dictionary.items():
            filter_criteria = {'OTP_VERSION': fields['OTP_VERSION']}
            collection.find_one_and_replace(filter_criteria, fields, upsert=True)


class HostBaselineReportDocument(BaselineReportDocument):
    """ Holds the report for otp-host information tracking """

    def __init__(self, file_template, baselines_data):
        """ Constructor """

        title = "Host Baselines Report"
        columns = ['OTP_VERSION', 'OTP_HOST_VERSION', 'PREVIOUS_BASELINE', 'PREV_REL_DATE']
        super(HostBaselineReportDocument, self).__init__(file_template, baselines_data, title, columns)

