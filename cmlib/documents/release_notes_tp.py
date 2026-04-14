#!/usr/bin/python
# ******************************************************************************
# * 
# *   (c) 2013-2015 Continental Automotive Systems, Inc., all rights reserved
# * 
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from 
# *   Continental Automotive Systems, Inc. is strictly forbidden.                                  
# *   
# *   Filename:     release_notes_tp.py
# * 
# *   Description:  This python provides the classed needed to create a RN document
# *
# *   Revision History:
# * 
# *   CQ#    Author           Date          Description of Change(s)
# *   -----  -------------    ----------    ------------------------------------------
# *			 A. Gutierrez     03/20/2015	init version
# ******************************************************************************
import operator

import os
import codecs
import datetime


################################################################################
#                                                                              #
# tp_rn_doc                                                                    #
# class for an object to handle the rn documentation for TP                    #
#                                                                              #
################################################################################
class tp_rn_doc:
    iBaseline_couples = []
    iFileTemplate = None
    iLoadedTemplate = []

    # __init__
    #   constructor for the merge tracker creator object
    #
    def __init__(self, aFileTemplate, aBaseline):
        self.iFileTemplate = aFileTemplate
        if os.name == 'nt':
            self.encoding = "cp1252"
        else:
            self.encoding = "utf-8"
        temp_txt = self.get_template_txt(self.iFileTemplate)
        self.iLoadedTemplate = temp_txt.splitlines()

        # parse aBaseline
        self.iBaseline = aBaseline.split('#')[-1]

    # get_template_txt
    #  reads html from template file
    #
    def get_template_txt(self, aFileName):
        #read template file
        print("Using encoding: ", self.encoding)
        if os.name == 'posix':
            config_src = codecs.open(aFileName, "r", self.encoding, 'ignore')
        else:
            config_src = open(aFileName)

        config_txt = config_src.read()
        config_src.close()

        return config_txt


    # save_template
    #  reads html from template file
    #
    def save_template(self, aFileName):
        print("Saving file with encoding ", self.encoding)
        file_target = codecs.open(aFileName, "w", encoding=self.encoding)
        line_ending = '\r\n'
        for line in self.iLoadedTemplate:
            file_target.write(line + line_ending)
        file_target.close()




    # get_cr_txt
    #   returns a mht row for the cr
    #
    def get_included_cr_txt(self, aCr_id, aCr_head, aCr_status, aCr_severity, aCr_type):
        cr_section_start = self.iLoadedTemplate.index("SECTION_9.1_TEMPLATE_START")
        cr_section_end = self.iLoadedTemplate.index("SECTION_9.1_TEMPLATE_END")
        cr_section = self.iLoadedTemplate[cr_section_start + 1:cr_section_end]

        cr_section_txt = ""
        for aline in cr_section:
            cr_section_txt += aline + "\n"

        cr_section_txt = cr_section_txt.replace("9.1.CR_ID", aCr_id)
        cr_section_txt = cr_section_txt.replace("9.1.CR_HEADER", aCr_head)
        cr_section_txt = cr_section_txt.replace("9.1.CR_STATUS", aCr_status)
        cr_section_txt = cr_section_txt.replace("9.1.CR_SEVERITY", aCr_severity)
        cr_section_txt = cr_section_txt.replace("9.1.CR_TYPE", aCr_type)

        return cr_section_txt


    # insert_component_txt
    #   inserts a mht row for the cr
    #
    def insert_included_cr_txt(self, aSection):
        insertion_tag = "<!-- CM_INSERT_POINT_SECTION_9.1 -->"
        insertion_pos = self.iLoadedTemplate.index(insertion_tag)

        new_rows = aSection.splitlines()
        i = 0
        while (i < len(new_rows)):
            self.iLoadedTemplate.insert(insertion_pos + 1 + i, new_rows[i])
            i += 1


    # get_pr_txt
    #   returns a mht row for the pr
    #
    def get_included_pr_txt(self, aCr_id, aCr_head, aCr_status, aCr_severity, aCr_type):
        cr_section_start = self.iLoadedTemplate.index("SECTION_9.2_TEMPLATE_START")
        cr_section_end = self.iLoadedTemplate.index("SECTION_9.2_TEMPLATE_END")
        cr_section = self.iLoadedTemplate[cr_section_start + 1:cr_section_end]

        cr_section_txt = ""
        for aline in cr_section:
            cr_section_txt += aline + "\n"

        cr_section_txt = cr_section_txt.replace("9.2.PR_ID", aCr_id)
        cr_section_txt = cr_section_txt.replace("9.2.PR_HEADER", aCr_head)
        cr_section_txt = cr_section_txt.replace("9.2.PR_STATUS", aCr_status)
        cr_section_txt = cr_section_txt.replace("9.2.PR_SEVERITY", aCr_severity)
        cr_section_txt = cr_section_txt.replace("9.2.PR_TYPE", aCr_type)

        return cr_section_txt


    # insert_component_txt
    #   inserts a mht row for the pr
    #
    def insert_included_pr_txt(self, aSection):
        insertion_tag = "<!-- CM_INSERT_POINT_SECTION_9.2 -->"
        insertion_pos = self.iLoadedTemplate.index(insertion_tag)

        new_rows = aSection.splitlines()
        i = 0
        while (i < len(new_rows)):
            self.iLoadedTemplate.insert(insertion_pos + 1 + i, new_rows[i])
            i += 1


    # insert_component_txt
    #   inserts a mht row for the cr
    #
    def insert_open_pr_txt(self, aSection):
        insertion_tag = "<!-- CM_INSERT_POINT_SECTION_10 -->"
        insertion_pos = self.iLoadedTemplate.index(insertion_tag)

        new_rows = aSection.splitlines()
        i = 0
        while (i < len(new_rows)):
            self.iLoadedTemplate.insert(insertion_pos + 1 + i, new_rows[i])
            i += 1


    # get_pr_txt
    #   returns a mht row for the pr
    #
    def get_open_pr_txt(self, aCr_id, aCr_head, aCr_status, aCr_severity, aCr_reference):
        cr_section_start = self.iLoadedTemplate.index("SECTION_10_TEMPLATE_START")
        cr_section_end = self.iLoadedTemplate.index("SECTION_10_TEMPLATE_END")
        cr_section = self.iLoadedTemplate[cr_section_start + 1:cr_section_end]

        cr_section_txt = ""
        for aline in cr_section:
            cr_section_txt += aline + "\n"

        cr_section_txt = cr_section_txt.replace("10.NEW_ID", aCr_id)
        cr_section_txt = cr_section_txt.replace("10.NEW_HEADER", aCr_head)
        cr_section_txt = cr_section_txt.replace("10.NEW_STATUS", aCr_status)
        cr_section_txt = cr_section_txt.replace("10.NEW_SEVERITY", aCr_severity)
        cr_section_txt = cr_section_txt.replace("10.NEW_REFERENCE", aCr_reference)

        return cr_section_txt


    # insert_component_txt
    #   inserts a mht row for the cr
    #
    def insert_critical_pr_txt(self, aSection):
        insertion_tag = "<!-- CM_INSERT_POINT_SECTION_11 -->"
        insertion_pos = self.iLoadedTemplate.index(insertion_tag)

        new_rows = aSection.splitlines()
        i = 0
        while (i < len(new_rows)):
            self.iLoadedTemplate.insert(insertion_pos + 1 + i, new_rows[i])
            i += 1


    # get_pr_txt
    #   returns a mht row for the pr
    #
    def get_critical_pr_txt(self, aCr_id, aCr_head, aCr_status, aCr_severity, aCr_reference):
        cr_section_start = self.iLoadedTemplate.index("SECTION_11_TEMPLATE_START")
        cr_section_end = self.iLoadedTemplate.index("SECTION_11_TEMPLATE_END")
        cr_section = self.iLoadedTemplate[cr_section_start + 1:cr_section_end]

        cr_section_txt = ""
        for aline in cr_section:
            cr_section_txt += aline + "\n"

        cr_section_txt = cr_section_txt.replace("11.REMAIN_ID", aCr_id)
        cr_section_txt = cr_section_txt.replace("11.REMAIN_HEADER", aCr_head)
        cr_section_txt = cr_section_txt.replace("11.REMAIN_STATUS", aCr_status)
        cr_section_txt = cr_section_txt.replace("11.REMAIN_SEVERITY", aCr_severity)
        cr_section_txt = cr_section_txt.replace("11.REMAIN_REFERENCE", aCr_reference)

        return cr_section_txt


    # insert_feature_txt
    #   inserts a mht row for the cr
    #
    def insert_feature_txt(self, aSection):
        insertion_tag = "<!-- CM_INSERT_POINT_SECTION_4.2 -->"
        insertion_pos = self.iLoadedTemplate.index(insertion_tag)

        new_rows = aSection.splitlines()
        i = 0
        while (i < len(new_rows)):
            self.iLoadedTemplate.insert(insertion_pos + 1 + i, new_rows[i])
            i += 1


    # get_feature_txt
    #   returns a mht row for the pr
    #
    def get_feature_txt(self, aCr_id, aCr_head, aCr_status, aCr_severity, aCr_reference):
        cr_section_start = self.iLoadedTemplate.index("SECTION_4.2_TEMPLATE_START")
        cr_section_end = self.iLoadedTemplate.index("SECTION_4.2_TEMPLATE_END")
        cr_section = self.iLoadedTemplate[cr_section_start + 1:cr_section_end]

        cr_section_txt = ""
        for aline in cr_section:
            cr_section_txt += aline + "\n"

        cr_section_txt = cr_section_txt.replace("4.2.CR_ID", aCr_id)
        cr_section_txt = cr_section_txt.replace("4.2.CR_HEADER", aCr_head)
        cr_section_txt = cr_section_txt.replace("4.2.CR_STATUS", aCr_status)
        cr_section_txt = cr_section_txt.replace("4.2.CR_SPECIFICATION", aCr_severity)
        cr_section_txt = cr_section_txt.replace("4.2.CR_RELEASE", aCr_reference)

        return cr_section_txt


    def update_tokens(self, aToken, aText):
        """
        update_tokens
        replaces all ocurrences of a token by the indicated text
        """
        
        #TODO, change search approach
        for i, line in enumerate(self.iLoadedTemplate):
            self.iLoadedTemplate[i] = line.replace(aToken, aText)
