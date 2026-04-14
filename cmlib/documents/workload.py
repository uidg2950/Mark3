#!/usr/bin/python
# ******************************************************************************
# * 
# *   (c) 2013-2014 Continental Automotive Systems, Inc., all rights reserved
# * 
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from 
# *   Continental Automotive Systems, Inc. is strictly forbidden.-
# *   
# *   Filename:     workload.py
# * 
# *   Description:  This python provides the classed needed to create a 
# *                 workload document
# *
# *   Revision History:
# * 
# *   CQ#    Author           Date          Description of Change(s)
# *   -----  -------------    ----------    ------------------------------------
# *          A. Quintero      11/04/2014    init version
# *          A. Gutierrez     11/04/2014    Adding field for Synopsis
# *          A. Quintero      11/05/2014    Adding insert_table method
# *          A. Quintero      01/15/2015    Inheritance from Document
# *          A. Quintero      01/16/2015    Adding add_head method
# ******************************************************************************

import shutil
import sys
import cmd
import os
import subprocess
import datetime

from cmlib.documents.document import Document


class WorkloadDocument(Document):

    # __init__
    #   constructor for the merge tracker creator object
    #
    def __init__(self, aFileTemplate, aDb_id, aSynergy_host, aSynergy_db, aId_pairs):

        Document.__init__(self, aFileTemplate)
        self.add_disclaimer()
        self.add_head(aDb_id, aSynergy_host, aSynergy_db, aId_pairs)

    def add_head(self, aDb_id, aSynergy_host, aSynergy_db, aId_pairs):
        insertion_point = '<!-- CM_HEADER_INSERT_POINT -->'

        tmp_header = "                    "
        for user_id_pair in sorted(aId_pairs):
            tmp_header += "                 <li><a href=\"#{1}\">{0}</a></li>\n"
            tmp_header = tmp_header.format(user_id_pair[0], user_id_pair[1])

        head_txt=r"""
            <div id="header" style="width: 90%; color: white ;background-color: blue ;border: 1px solid gray;">
                <h2>Rational Change CRs/PRs Implemention&Supervisor</h2>
            </div>

            <br />

            <div style="width: 90%; padding-top: 10px">
                <div style="float: left">
                    <ul>
                        {0}
                    </ul>
                </div>

                <div style="float: right">
                    <p>DB_ID: {1}</p>
                    <p>HOST:  {2}</p>
                    <p>DB:    {3}</p>
                </div>
            </div>
        """

        head_txt = head_txt.format(tmp_header, aDb_id, aSynergy_host, aSynergy_db)
        self.insert_text(insertion_point, head_txt)


    # get_row_txt,
    #   returns a html row that can be inserted in the html workload template
    #
    def get_row_txt(self, dev_id, cr_details):

        dev_crpr  = cr_details[0]
        dev_type  = cr_details[1]
        dev_status  = cr_details[2]
        dev_severity  = cr_details[3]
        dev_analysis  = cr_details[4]
        dev_supervisor  = cr_details[5]
        dev_owner  = cr_details[6]
        dev_synopsis = cr_details[7]

        temp_row=  "<tr>\n"
        temp_row+= "  <td>" + dev_id + "</td>\n"
        temp_row+= "  <td>" + dev_crpr + "</td>\n"
        temp_row+= "  <td>" + dev_type + "</td>\n"
        temp_row+= "  <td>" + dev_status + "</td>\n"
        temp_row+= "  <td>" + dev_severity + "</td>\n"
        temp_row+= "  <td>" + dev_analysis + "</td>\n"
        temp_row+= "  <td>" + dev_supervisor + "</td>\n"
        temp_row+= "  <td>" + dev_owner + "</td>\n"
        temp_row+= "  <td>" + dev_synopsis + "</td>\n"
        temp_row+= "</tr>\n"

        return temp_row

    # insert_row,
    #   inserts a line (which ideally should contain a row with information) into the workload contents
    #
    def insert_row(self, single_row, insertion_tag):
        offset = 1
        insertion_pos= self.iLoadedTemplate.index(insertion_tag) + offset
        new_rows= single_row.splitlines()
        for i in range(len(new_rows)):
            self.iLoadedTemplate.insert(insertion_pos + i, new_rows[i])

    # insert_header,
    #   inserts a set of rows along with their header informatio
    #
    def insert_table(self, multiple_rows, uid, insertion_tag):
        offset = 1
        insertion_pos= self.iLoadedTemplate.index(insertion_tag) + offset
        html_toInsert="<a id=\"{0}\"></a>\n".format(uid)
        html_toInsert+= "<table>\n"
        html_toInsert+= "  <thead>\n"
        html_toInsert+= "    <tr>\n"
        html_toInsert+= "      <th class=\"150px\">ID</th>\n"
        html_toInsert+= "      <th class=\"150px\">CR/PR</th>\n"
        html_toInsert+= "      <th class=\"150px\">TYPE</th>\n"
        html_toInsert+= "      <th class=\"100px\">STATUS</th>\n"
        html_toInsert+= "      <th class=\"100px\">SEVERITY</th>\n"
        html_toInsert+= "      <th class=\"100px\">ANALYSIS</th>\n"
        html_toInsert+= "      <th class=\"100px\">SUPERVISOR</th>\n"
        html_toInsert+= "      <th class=\"100px\">OWNER</th>\n"
        html_toInsert+= "      <th class=\"100px\">SYNOPSIS</th>\n"
        html_toInsert+= "    </tr>\n"
        html_toInsert+= "  </thead>\n"
        html_toInsert+= "  <tbody>\n"

        for row in multiple_rows:
            html_toInsert+= row

        html_toInsert+= "  </tbody>\n"
        html_toInsert+= "</table>\n"
        html_toInsert+= "<br/>\n"

        new_rows= html_toInsert.splitlines()
        for i in range(len(new_rows)) :
            self.iLoadedTemplate.insert(insertion_pos + i, new_rows[i])
