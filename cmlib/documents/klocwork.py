#!/usr/bin/python
# ******************************************************************************
# *
# *   (c) 2013-2014 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:     kw.py
# *
# *   Description:  This python provides the classed needed to create a
# *                 kw document
# *
# *   Revision History:
# *
# *   CQ#    Author           Date          Description of Change(s)
# *   -----  -------------    ----------    -----------------------------------
# *          A. Quintero      11/28/2014    init version
# *          A. Quintero      02/20/2015    Report doesn't show zeroes
# *          A. Quintero      02/25/2015    Adding property iKwProject
# *          A. Quintero      03/05/2015    Adding property iKwProjectId
# *****************************************************************************
import os.path
import urllib.request

from cmlib.documents.document import BuildDocument



###############################################################################
# #
#   kw_doc                                                                    #
#   class for an object to handle the kw documentation                        #
#                                                                             #
###############################################################################
from cmlib.kw.util import filter_new_issues, filter_open_issues, filter_fixed_issues, new_issues_raw
from cmlib.util.util import createdir


class KlocworkDocument(BuildDocument):
    def __init__(self, aFileTemplate, aKw_server, aBaseline, aProject, aKwProject, aKwProjectId, module_name=None, aTitle=None):
        """
        constructor for the klocwork creator object

        Keyword arguments:
        file_template  -- Source document
        aTitle         -- A string to be insrted at the <title> tag
        aInsertFooter  -- Boolean value that indiates if header info is needed
        """
        self.iKw_server = aKw_server
        self.iBaseline = aBaseline
        self.iProject = aProject
        self.module_name = module_name
        self.iKwProject = aKwProject
        self.iKwProjectId = aKwProjectId

        # Reporting purposes
        self.kw_build_url = "https://{kw_server}/review/insight-review.html#builds_goto:project={kwprojectid}"
        self.kw_build_url = self.kw_build_url.format(kw_server=self.iKw_server, kwprojectid=self.iKwProjectId)

        if not aTitle:
            aTitle = "Klocwork analysis for {0}".format(self.iBaseline)

        super(KlocworkDocument, self).__init__(aFileTemplate, aRelease=aProject, aBaseline=aBaseline, aTitle=aTitle)

    def insert_graph(self, jenkins_url, save_to):
        """
           Retrieves prah from an url and save it to disk
           also  insert an <img> tag pointing to that image
        """
        print("INFO: TRYING TO DOWNLOAD {0}".format(jenkins_url))

        try:
            urllib.request.urlretrieve(jenkins_url, save_to)
        except urllib.error.HTTPError:
            raise

    def insert_summary(self, reports, module_name=None, force_header=False, detailed=False):
        """
        inserts html text like klocwork server page
        """

        title = ""      # default, not a module
        query_row = ""
        detail_str = ""
        total_new_issues = 0
        total_open_issues = 0
        total_fixed_issues = 0
        issue_anchor = '<a href="{1}">{0}</a>'
        issue_list_str = '<li>[{0}|<a href="{1}">{1}</a>]</li>'
        insertion_point = "<!-- CM_TABLE_INSERT_POINT -->"
        raw_text = ''
        summary_txt = r"""
            <div class="container" style="border: 1px dashed;">
                <div class="left">
                    <h3>
                        {title}
                        <p> {module} </p>
                        {detail}
                    </h3>
                </div>
                <div>
                    {query_row}
                </div>
            </div>
            {raw_text}
        """

        for report in reports:
            query_row += """
                <div style="text-align: right">
                    <h4>
                        {query_title}
                        {new_row}
                        {open_row}
                        {fixed_row}
                    </h4>
                </div>
            """
            category, all_issues_list = report
            query_title = """<span style="text-align: right">{0} &nbsp;: </span>""".format(category)

            new_issues_list = list(filter(filter_new_issues, all_issues_list))
            open_issues_list = list(filter(filter_open_issues, all_issues_list))
            fixed_issues_list = list(filter(filter_fixed_issues, all_issues_list))

            new_issues_count = len(new_issues_list)
            open_issues_count = len(open_issues_list)
            fixed_issues_count = len(fixed_issues_list)

            new_row = r'<img src="{warning}">&nbsp;<font color="#0084ea">New: {0} <i>{1}</i></font>'
            open_row = r'<img src="{notepad}">&nbsp;<font color="#0084ea">Open: {0} <i>{1}</i></font>'
            fixed_row = r'<img src="{setting}">&nbsp;<font color="#0084ea">Fixed: {0} <i>{1}</i></font>'

            new_row = new_row.format(new_issues_count, "", warning=self.images['warning']) if new_issues_count else ""
            open_row = open_row.format(open_issues_count, "", notepad=self.images['notepad'])
            fixed_row = fixed_row.format(fixed_issues_count, "", setting=self.images['setting']) if fixed_issues_count else ""

            # Calculate detailed view
            if detailed:
                # Fill detailed information with OPEN issues
                issue_list = open_issues_list
                detail_list = [issue_anchor.format(issue.id, issue.url) for issue in issue_list]
                detail_str += ', '.join(detail_list)

                # Raw list is intended for JIRA, reporting only new issues
                issue_list = new_issues_list
                detailed_raw_text = '<br />'.join(issue_list_str.format(issue.id, issue.url) for issue in issue_list)
                raw_text += detailed_raw_text

            total_new_issues += new_issues_count
            total_open_issues += open_issues_count  # We keep a count of all the categories
            total_fixed_issues += fixed_issues_count
            query_row = query_row.format(query_title=query_title, new_row=new_row, open_row=open_row, fixed_row=fixed_row)

        if detailed and module_name and total_new_issues:
            raw_text = '*{} New issues for {}:* <br/><br/>'.format(total_new_issues, module_name) + raw_text
            raw_text = new_issues_raw.format(raw_text=raw_text)

        if force_header or not module_name:
            module_name = "All" if not module_name else module_name
            title = """
            <a href="{kw_build_url}">
                {kwproject} [{baseline}]
            </a>
            """.format(baseline=self.iBaseline, kw_build_url=self.kw_build_url, kwproject=self.iKwProject, module=module_name, query_row=query_row, title=title)

        summary_txt = summary_txt.format(baseline=self.iBaseline, detail=detail_str, kw_server=self.iKw_server,
                                         kwproject=self.iKwProject, kwprojectid=self.iKwProjectId, module=module_name,
                                         query_row=query_row, title=title, raw_text=raw_text)

        # Always display the total or display modules when open or fixed issues are present
        if module_name == "All" or ((total_open_issues + total_fixed_issues) and module_name != "All"):
            self.insert_text(insertion_point, summary_txt)

    def insert_definitions(self, kpi_query):
        insertion_point = "<!-- CM_INSERTION_ARTIFACTS -->"
        title = kpi_query['title']
        query = kpi_query['query']
        definition_text = r'''<span style="overflow: hidden">
            <b>{title}</b>: <i>{query}</i>
        </span>
        <br/>'''
        query = ', '.join(_ for _ in query.split(','))
        definition_text = definition_text.format(title=title, query=query)
        self.insert_text(insertion_point, definition_text)

    def save_template(self, document_dir, module_name=None):
        """
        """
        # Sanitize the inputs
        docdir = document_dir.strip()
        release = self.release_id
        baseline = self.iBaseline

        # if it's a new baseline, prepare the directory
        release_dir = os.path.join(docdir, release)
        createdir(release_dir)

        baseline_dir = os.path.join(release_dir, baseline)
        createdir(baseline_dir)

        if module_name:
            module_name = '_{}'.format(module_name)
            baseline_dir = os.path.join(baseline_dir, 'klocwork')
            createdir(baseline_dir)
        else:
            module_name = ''

        filename = r'{0}_KLOCWORK{1}.html'.format(baseline, module_name)

        # Create the full path and save it
        aFileName = os.path.join(baseline_dir, filename)
        return BuildDocument.save_template(self, aFileName)
