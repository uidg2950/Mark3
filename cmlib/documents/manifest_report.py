#!/usr/bin/python
# *****************************************************************************
# *
# *  (c) 2016 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename:
# *
# *  Description:
# *
# *  Revision History:
# *
# ******************************************************************************
import re
from cmlib.documents.document import Document
from cmlib.util import util
from cmlib.util.util import confluence_css_style
from cmlib.util.util import COMMIT_HASH_PATTERN as hp

default_revision = '-'

class ManifestReportDocument(Document):
    '''

    '''
    def __init__(self, aFileTemplate, manifest_report):
        '''

        :param aFileTemplate:
        :param manifest_report:
        :return:
        '''
        self.title = "Manifest Report"
        self.manifest_report = manifest_report

        self.gerrit_host = util.gerrit_host
        self.gerrit_url = util.gerrit_url

        self.package_url = '{gerrit_url}/gitweb?p={package}.git;a=summary'

        Document.__init__(self, aFileTemplate, self.title)

    def insert_table(self, sort_function=None):
        """

        :param sort_function:  used to sort the columns order
        :return:
        """
        columns = self.manifest_report.columns[:]
        rows = self.manifest_report.rows[:]
        data = self.manifest_report.data

        if sort_function:
            columns = sorted(columns, key=sort_function, reverse=True)

        html_toInsert = '''<div style="width: 100.0%;padding-top: 10.0px;">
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
            </table>
        </div>'''

        columns.insert(0, 'Package')
        th_rows = '\n'.join('<th style="color: white;">{}</th>'.format(c) for c in columns)

        row = r'''
            <tr>
                {td}
            </tr>'''
        td = '<td>{}</td>'

        td_rows = ''
        for package in rows:
            td_line = td.format(package)
            for branch in columns[1:]:
                branch_projects = data[branch].projects
                try:
                    project_package = branch_projects[package]
                    # Depending on the object feeding: Manifest or JenkinsJobConfig
                    if isinstance(project_package, list):
                        revisions = [_.revision for _ in project_package]
                    else:
                        revisions = project_package.revisions
                except KeyError:
                    revisions = [default_revision]

                # Sort the revisions to avoid unnecessary changes in the page
                revisions = sorted(revisions) if len(revisions) > 1 else revisions

                # If it's a fixed commit/hash shorten it to 9 characters
                td_line += td.format('<br />'.join(_[:9] if hp.match(_) else _ for _ in revisions))

            td_rows += row.format(td=td_line)

        self.html_results = html_toInsert.format(td_rows=td_rows, th_rows=th_rows, style=confluence_css_style)
        self.insert_text(self.table_insert_point, self.html_results)