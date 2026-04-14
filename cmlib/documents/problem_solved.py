#!/usr/bin/python
# ******************************************************************************
# * 
# *   (c) 2013-2014 Continental Automotive Systems, Inc., all rights reserved
# * 
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from 
# *   Continental Automotive Systems, Inc. is strictly forbidden.                                  
# *   
# *   Filename:     problem_solved.py
# * 
# *   Description:  This python provides the classed needed to create a 
# *                 problem_solved document
# *
# *   Revision History:
# * 
# *   CQ#    Author           Date          Description of Change(s)
# *   -----  -------------    ----------    -----------------------------------
# *          A. Quintero      11/04/2014    init version
# *****************************************************************************

from cmlib.documents.document import Document

################################################################################
#                                                                              #
#    problem_doc                                                               #
#    class for an object to handle the problem_solved documentation            #
#                                                                              #
################################################################################
class ProblemDocument(Document):

    # __init__
    #   constructor for the merge tracker creator object
    #
    def __init__(self, aFileTemplate, aDate, aPlatform):
        aTitle = "Solved PRs in {0}/{1} for {2}"
        self.aTitle = aTitle.format(aDate.month, aDate.year, aPlatform)

        Document.__init__(self, aFileTemplate, self.aTitle)
        self.add_disclaimer()
        self._add_head(aDate, aPlatform)

    def _add_head(self, aDate, aPlatform):
        insertion_point = '<!-- CM_HEADER_INSERT_POINT -->'
        head_txt = """
    <span style="margin-top:20px">
        From implementation to testing complete, {0}
    </span>
    <hr/>
        """
        head_txt = head_txt.format(self.aTitle)
        self.insert_text(insertion_point, head_txt)

    # get_row_txt,
    #   returns a html row that can be inserted in the html problem_solved template
    #
    def get_row_txt(self, aNumber, aSeverity, aEffort, aSdate, aSinopsys):
        
        sIsOdd= "odd" if self.is_odd else ""

        temp_row="""
            <tr class="{0}">
                <td> {1} </td>
                <td> {2} </td>
                <td> {3} </td>
                <td> {4} </td>
                <td> {5} </td>
            </tr>
        """

        temp_row = temp_row.format(sIsOdd, aNumber, aSeverity, aEffort, aSdate,aSinopsys)
        self.is_odd = not self.is_odd
        return temp_row

    def insert_table(self,  multiple_rows):
        insertion_tag = "<!-- CM_TABLE_INSERT_POINT -->"
        html_toInsert = """
        <div style="width: 90%; padding-top: 10px">
            <table>
                <thead>
                  <tr>
                    <th class=\"150px\">PR NUMBER</th>
                    <th class=\"150px\">SEVERITY</th>
                    <th class=\"50px\">EFFORT(hrs)</th>
                    <th class=\"100px\">DATE</th>
                    <th class=\"150px\">SINOPSYS</th>
                  </tr>
                </thead>
                <tbody>
            {0}
                </tbody>
            </table>
        </div>
        """

        rows = ''.join(row for row in multiple_rows)
        html_toInsert = html_toInsert.format(rows)
        self.insert_text(insertion_tag, html_toInsert)
