#!/usr/bin/python
# ******************************************************************************
# *
# *   (c) 2013-2014 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:    move_form.py
# *
# *   Description:
# *
# *   Revision History:
# *
# *   CQ#    Author           Date          Description of Change(s)
# *   -----  -------------    ----------    ------------------------------------
# *          A. Gutierrez     09/03/2014    init version
# ******************************************************************************

import os

from cmlib.util.util import createdir
from cmlib.documents.document import BuildDocument


class MoveFormDocument(BuildDocument):

    def __init__(self, aFileTemplate, aRelease, aBaseline, aTitle=""):
        """
        """
        super(MoveFormDocument, self).__init__(aFileTemplate, aRelease, aBaseline,
                                     aTitle, aInsertFooter=False, aInsertSignature=False)

        self.iBaseline = aBaseline

    # get_row_txt,
    #   returns a html row that can be inserted in the html
    #
    @staticmethod
    def get_row_txt(obj_name, obj_old_ver, obj_new_ver, obj_path, obj_task, obj_diff_list):
        temp_row = " <tr height=3D19 style=3D'height:14.4pt'>\n"
        temp_row += "  <td height=3D19 class=3Dxl66 style=3D'height:14.4pt;border-top:none'>"+obj_name+"</td>\n"
        temp_row += "  <td class=3Dxl66 style=3D'border-top:none;border-left:none'>"+obj_old_ver+"</td>\n"
        temp_row += "  <td class=3Dxl66 style=3D'border-top:none;border-left:none'>"+obj_new_ver+"</td>\n"
        temp_row += "  <td class=3Dxl66 style=3D'border-top:none;border-left:none'>"+obj_path+"</td>\n"
        temp_row += "  <td class=3Dxl66 style=3D'border-top:none;border-left:none'>"+obj_task+"</td>\n"
        temp_row += "  <td class=3Dxl67 width=3D726 style=3D'border-top:none;border-left:none;width:545pt'>"

        for obj_diff in obj_diff_list:
            temp_row += obj_diff + "<br>"
        temp_row += "</td> </tr>\n"

        return temp_row

    # insert_row,
    #   inserts a line (which ideally should contain a row with information) into the contents
    #
    def insert_row(self, single_row):
        insertion_tag = "<!-- CM_INSERT_POINT -->"
        insertion_pos = self.iLoadedTemplate.index(insertion_tag) + 1
        new_rows = single_row.splitlines()
        for i in range(len(new_rows)):
            self.iLoadedTemplate.insert(insertion_pos + i, new_rows[i])

    def save_template(self, aDocumentDir):
        """
        """
        # Sanitize the inputs
        docdir = aDocumentDir.strip()
        release = self.release_id
        baseline = self.iBaseline

        # if it's a new baseline, prepare the directory
        release_dir = os.path.join(docdir, release)
        createdir(release_dir)

        baseline_dir = os.path.join(release_dir, baseline)
        createdir(baseline_dir)

        # Create the full path and save it
        aFileName = os.path.join(baseline_dir, r'{0}_MF.xls'.format(baseline))
        return BuildDocument.save_template(self, aFileName)

    def save_template_without_dir(self, aDocumentDir):
        """ Temp solution for NT legacy compatibility
        """
        docdir = aDocumentDir.strip()

        # Create the full path and save it
        aFileName = os.path.join(docdir, r"Move_Form.mht")
        BuildDocument.save_template(self, aFileName)

        return aFileName
