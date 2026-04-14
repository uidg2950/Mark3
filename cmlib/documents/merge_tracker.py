#!/usr/bin/python
# ******************************************************************************
# *
# *   (c) 2013-2014 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:     merge_tracker.py
# *
# *   Description:  This python provides the classed needed to create a merge tracker document
# *
# ******************************************************************************
import os
import re

from cmlib.jira.util import jira_server
from cmlib.util import util
from cmlib.util.util import createdir
from cmlib.documents.document import BuildDocument

gerrit_url = util.gerrit_url

class MergeTrackerDocument(BuildDocument):
    def __init__(self, aFileTemplate, aRelease, aBaseline, aPreviousBaseline=None):
        """
        constructor for the merge tracker creator object

        Keyword arguments:
        file_template       --
        aRelease            --
        aBaseline           --
        aPreviousBaseline   --
        """
        previous = aPreviousBaseline if aPreviousBaseline else ""
        title = "{} > {}".format(aBaseline, previous)
        super(MergeTrackerDocument, self).__init__(aFileTemplate, aRelease, aBaseline, aTitle=title)
        self.add_title()

        self.table_header = """
            <table>
                <thead>
                    <tr>
                        <th class="100px">Date</th>
                        <th class="100px">Baseline</th>
                        <th class="100px">CR/PR ID</th>
                        <th class="200px">CR/PR Headline</th>
                        <th class="100px">Author</th>
                        <th class="100px">Tasks</th>
                        <th class="200px">Notes</th>
                        <th class="100px">Component Change</th>
                    </tr>
                </thead>
            <tbody>"""

    def get_row_txt(self, bl_date, bl_name, cr_id, cr_head, cr_component, task_author, task_num, task_head):
        """
        get_row_txt
            returns a html row that can be inserted in the html problem_solved template
        Keyword arguments:
            bl_date     --
            bl_name     --
            cr_id       --
            cr_head     --
            cr_componen --
            task_author --
            task_num    --
            task_head   --
        """
        sIsOdd = "odd" if self.is_odd else ""

        temp_row = r"""
        <tr class="{sIsOdd}">
            <td> {bl_date} </td>
            <td> {bl_name} </td>
            <td> {cr_id} </td>
            <td> {cr_head} </td>
            <td> {task_author} </td>
            <td> {task_num} </td>
            <td> {task_head} </td>
            <td> {cr_component} </td>
        </tr>"""

        temp_row = temp_row.format(sIsOdd=sIsOdd, bl_date=bl_date,
                                   bl_name=bl_name, cr_id=cr_id,
                                   cr_head=cr_head, task_author=task_author,
                                   task_num=task_num, task_head=task_head,
                                   cr_component=cr_component )

        self.is_odd = not self.is_odd
        return temp_row

    def insertTable(self, multiple_rows):
        """
        Description:
        Keyword arguments:
            multiple_rows   --
        """
        insertion_pos = self.iLoadedTemplate.index(self.table_insert_point)
        insertion_pos += 1  # offset of 1

        # rows should follow the same format
        for row in multiple_rows:
            self.table_header += row

        self.table_header += """
            </tbody>
        </table>"""

        new_rows = self.table_header.splitlines()
        for i in range(len(new_rows)):
            self.iLoadedTemplate.insert(insertion_pos + i, new_rows[i])

    def save_template(self, aDocumentDir, aSpecificName=""):
        """

        :param aDocumentDir:
        :param aSpecificName:
        :return:
        """
        # Sanitize the inputs
        docdir = aDocumentDir.strip()
        release = self.release_id
        baseline = self.baseline_name

        # if it's a new baseline, prepare the directory
        release_dir = os.path.join(docdir, release)
        createdir(release_dir)

        baseline_dir = os.path.join(release_dir, baseline)
        createdir(baseline_dir)

        # Create the full path and save it
        if (aSpecificName != "") and (".html" in aSpecificName):
            aFileName = os.path.join(baseline_dir, r'{0}.html'.format(aSpecificName))
        else:
            aFileName = os.path.join(baseline_dir, r'{0}.html'.format(baseline))

        return BuildDocument.save_template(self, aFileName)

    def save_template_withoutDir(self, aDocumentDir) :
        """ Temp solution for NT legacy
        """
        # Sanitize the inputs
        docdir = aDocumentDir.strip()

        # Create the full path and save it
        aFileName = os.path.join(docdir, r"Merge_Tracker.html")
        BuildDocument.save_template(self, aFileName)

        return aFileName

class OTPMergeTrackerDocument(MergeTrackerDocument):

    def __init__(self, aFileTemplate, aRelease, aBaseline, aPreviousBaseline=None):
        super(OTPMergeTrackerDocument, self).__init__(aFileTemplate, aRelease, aBaseline, aPreviousBaseline)

        self.table_header = """
            <table>
                <thead>
                    <tr>
                        <th class="100px">Date</th>
                        <th class="100px">CR/PR ID</th>
                        <th class="100px">Author</th>
                        <th class="100px">Commit</th>
                        <th class="200px">Notes</th>
                        <th class="100px">Component Change</th>
                    </tr>
                </thead>
            <tbody>"""

    def get_row_txt(self, bl_date, cr_id, cr_component, task_author, task_num, task_head):
        """

        :param bl_date:
        :param cr_id:
        :param cr_component:
        :param task_author:
        :param task_num:
        :param task_head:
        :return:
        """
        cr_id_links = ''
        sIsOdd = "odd" if self.is_odd else ""

        temp_row = r"""
        <tr class="{sIsOdd}">
            <td> {bl_date} </td>
            <td> {cr_id} </td>
            <td> {task_author} </td>
            <td> {task_num} </td>
            <td> {task_head} </td>
            <td> {cr_component} </td>
        </tr>"""

        task_num = re.sub(r'change-id: (I[0-9a-f]+)', r'Change-id: <a href="{}/#/q/change:\1">\1</a>'.format(gerrit_url), task_num, flags=re.IGNORECASE)
        cr_list = re.split(r'[\s,]', cr_id)
        for cr in cr_list:
            cr_id_links += re.sub(r'(\w+-\d+)', r'<a href="{}browse/\1">\1</a>'.format(jira_server), cr, flags=re.IGNORECASE) + '<br />'
        temp_row = temp_row.format(sIsOdd=sIsOdd, bl_date=bl_date,
                                   cr_id=cr_id_links, task_author=task_author,
                                   task_num=task_num, task_head=task_head,
                                   cr_component=cr_component )

        self.is_odd = not self.is_odd
        return temp_row