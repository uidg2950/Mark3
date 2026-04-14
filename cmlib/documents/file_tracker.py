#!/usr/bin/python
# ******************************************************************************
# *
# *   (c) 2013-2015 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:     file_tracker.py
# *
# *   Description:  This python provides the classed needed to create a file tracker document
# *
# *   Revision History:
# *
# *   CQ#    Author           Date          Description of Change(s)
# *   -----  -------------    ----------    ------------------------------------------
# *          A. Gutierrez     05/13/2015    init version adapted from merge_tracker.py
# ******************************************************************************
import os
from cmlib.util.util import createdir
from cmlib.documents.document import BuildDocument


class FileTrackerDocument(BuildDocument):
    def __init__(self, aFileTemplate, aRelease, aBaseline):
        """
        constructor for the merge racker creator object

        Keyword arguments:
        file_template  -- Source document
        aTitle         -- A string to be inserted at the <title> tag
        aInsertFooter  -- Boolean value that indicates if header info is needed
        """
        super(FileTrackerDocument, self).__init__(aFileTemplate, aRelease, aBaseline)

    def get_row_txt(self, date, file_name, cr_list, author_list, component_name):
        """
        get_row_txt
            returns a html row that can be inserted in the html problem_solved template
        Keyword arguments:
            date        --
            file_name   --
            cr_list     --
            author_list --
            component   --
        """
        sIsOdd = "odd" if self.is_odd else ""

        temp_row = "<tr class=\"{0}\">\n".format(sIsOdd)
        temp_row += "  <td> {0} </td>\n".format(date)
        temp_row += "  <td> {0} </td>\n".format(file_name)
        temp_row += "  <td> {0} </td>\n".format(cr_list)
        temp_row += "  <td> {0} </td>\n".format(author_list)
        temp_row += "  <td> {0} </td>\n".format(component_name)
        temp_row += "</tr>\n"

        self.is_odd= not self.is_odd
        return temp_row

    def insertTable(self, multiple_rows):
        """
        Description:
        Keyword arguments:
            multiple_rows   --
        """
        insertion_pos = self.iLoadedTemplate.index(self.table_insert_point)
        insertion_pos += 1  # offset of 1

        to_insert = """
            <table>
                <thead>
                    <tr>
                        <th class="100px">Date</th>
                        <th class="100px">File Name</th>
                        <th class="100px">CR List</th>
                        <th class="200px">Author List</th>
                        <th class="100px">Component</th>
                    </tr>
                </thead>
            <tbody>"""

        # rows should follow the same format
        for row in multiple_rows:
            to_insert += row

        to_insert += """
            </tbody>
        </table>"""

        new_rows = to_insert.splitlines()
        for i in range(len(new_rows)):
            self.iLoadedTemplate.insert(insertion_pos + i, new_rows[i])

    def save_template(self, aDocumentDir, aSpecificName=""):
        """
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
            aFileName = os.path.join(baseline_dir, r'{0}'.format(aSpecificName))
        else:
            aFileName = os.path.join(baseline_dir, r'{0}.html'.format(baseline))

        return BuildDocument.save_template(self, aFileName)

    def save_template_withoutDir(self, aDocumentDir) :
        """ Temp solution for NT legacy
        """
        # Sanitize the inputs
        docdir = aDocumentDir.strip()

        # Create the full path and save it
        aFileName = os.path.join(docdir, r"File_Tracker.html")
        BuildDocument.save_template(self, aFileName)

        return aFileName
