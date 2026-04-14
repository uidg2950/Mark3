#!/usr/bin/python
# ******************************************************************************
# * 
# *   (c) 2013-2014 Continental Automotive Systems, Inc., all rights reserved
# * 
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from 
# *   Continental Automotive Systems, Inc. is strictly forbidden.                                  
# *   
# *   Filename:     release_notes.py
# * 
# *   Description:  This python provides the classed needed to create a merge tracker document
# *
# *   Revision History:
# * 
# *   CQ#    Author           Date          Description of Change(s)
# *   -----  -------------    ----------    ------------------------------------------
# *          A. Gutierrez     05/19/2014    init version
# *          A. Gutierrez     06/11/2014    Added PR capabilities
# *          A. Quintero      01/02/2015    Adding support for Unix/Linux
# *          A. Quintero      02/20/2015    Encoding changed the tag positions
# *          A. Quintero      05/06/2015    Adding method for KPI integration
# *          A. Quintero      09/01/2015    Add components for ETP_PLUS
# ************************************************************************************

import codecs
import datetime
import html
import operator
import os
import re

from cmlib.util import shared_drive
from cmlib.util import sanitize
from config.documents.release_notes.components import plus_components


# local? variables
span = "<span style=3D'mso-bookmark:_Toc130892034'><span style=3D'mso-bookmark:_Toc78360908'>{tag}</span></span>"
shared_style = "height:28.8pt;border-top:none;mso-border-top-alt:solid windowtext .5pt;padding:0cm 5.4pt 0cm 5.4pt;"
shared_style += "border-left:solid windowtext 1.0pt; border-bottom:solid windowtext 1.0pt;"
shared_style += "border-right:solid windowtext 1.0pt; mso-border-left-alt:solid windowtext 1.5pt;"
shared_style += "mso-border-alt:solid windowtext .5pt;"

def generate_span(content: str, replace: str) -> str:
    """
        Helper function to generate a span in KPI section
    :return:
    """
    try:
        content = content.format(span=span, style=shared_style)
        content = content.format(tag=replace)
    except KeyError:
        print("[{span}|{tag}|{style}] is required in the string")
    return content


class rn_doc:
    """
        class for an object to handle the release notes documentation
    """

    # TODO: Shouldn't these be part of the __init__?
    iBaseline_couples = []
    iFileTemplate = None
    iLoadedTemplate = []

    # __init__
    # constructor for the merge tracker creator object
    #
    def __init__(self, aFileTemplate, aBaseline):
        self.iFileTemplate = sanitize.sanitizePath(aFileTemplate)

        if os.name == 'nt':
            self.encoding = "cp1252"
        else:
            self.encoding = "utf-8"
        temp_txt = self.get_template_txt(self.iFileTemplate)
        self.iLoadedTemplate = temp_txt.splitlines()

        # parse aBaseline
        self.iBaseline = aBaseline.split('#')[-1]
        self.set_title("Release Notes for {0}".format(self.iBaseline))

    # get_template_txt
    #  reads html from template file
    #
    def get_template_txt(self, aFileName):
        """
            read template file
        """
        print("INFO: Using encoding: {encoding}".format(encoding=self.encoding))

        # In particular, the RN template is in a different codification which doesn't allow...
        if os.name == 'posix':
            # So we ignore strange characters
            config_src = codecs.open(aFileName, "r", self.encoding, 'ignore')
        else:
            # Otherwise NT will take care of that
            config_src = open(aFileName)

        config_txt = config_src.read()
        config_src.close()

        return config_txt

    def save_template(self, aFileName) -> None:
        """
            reads html from template file
        """
        print("Saving file with encoding ", self.encoding)
        file_target = codecs.open(aFileName, "w", encoding=self.encoding)
        line_ending = '\r\n'
        for line in self.iLoadedTemplate:
            file_target.write(line + line_ending)
        file_target.close()

        publish_location = aFileName.replace('/', '\\')  # TODO: add validation [if 'http' in publish_location]
        publish_location = publish_location.replace(r'\u01\app\jenkins', r'\\{}'.format(shared_drive))
        print("Document saved to: {0}".format(publish_location))

    def set_title(self, aTitle="Release Notes for "):
        """
            DOCSTRING
        """
        insertion_text = "<!-- CM_INSERT_POINT_TILE -->"
        insertion_pos = self.iLoadedTemplate.index(insertion_text)
        self.iLoadedTemplate[insertion_pos] = aTitle

    def get_component_txt(self, baseline):
        """
             returns a mht row for the component
        """

        baseline = baseline.split('#')[-1]
        component_section_start = self.iLoadedTemplate.index("SECTION_2_TEMPLATE_START")
        component_section_end = self.iLoadedTemplate.index("SECTION_2_TEMPLATE_END")
        component_section = self.iLoadedTemplate[component_section_start + 1:component_section_end]

        component_section_txt = ""
        for aline in component_section:
            component_section_txt += aline + "\n"

        match = re.match('(\w+)_(V\d{2}\.\d{2}\.\d{2})', baseline)  # matches: ABC_ABC_ABC_V00.00.00
        if match:
            version = match.group(2)
            component = match.group(1)
        else:
            component = plus_components[baseline]['component']
            version = plus_components[baseline]['version']
            baseline = plus_components[baseline]['baseline']

        print(component, baseline, version)
        if 'bolero' in component.lower() or 'tvip' in component.lower():
            s19_images = """{end_line} Images:
                {end_line}({baseline}.s19)
                {end_line} app_bsp.s19
                {end_line} app_bsp_crc_only.s19
                {end_line} app_bsp_formatted.s19
                {end_line} Basic.elo
                {end_line} Basic.map
                {end_line} Basic.out
                {end_line} Basic.s19
                {end_line} boot.s19
                {end_line} boot_crc_only.s19
                {end_line} fbl_formatted.s19
                {end_line} SBoot.elo
                {end_line} SBoot.map
                {end_line} SBoot.out
                {end_line} SBoot.s19
            """.format(baseline=baseline, end_line="<br />")
            baseline += s19_images

        # add images to the bolero

        component_section_txt = component_section_txt.replace("2.BL_COMPONENT", component)
        component_section_txt = component_section_txt.replace("2.BL_NAME", baseline)
        component_section_txt = component_section_txt.replace("2.BL_VERSION", version)
        component_section_txt = component_section_txt.replace("2.BL_STATUS", "(un)changed")

        return component_section_txt

    def insert_component_txt(self, aSection):
        """
            inserts a mht row for the component
        """
        insertion_tag = "<!-- CM_INSERT_POINT_SECTION_2 -->"
        insertion_pos = self.iLoadedTemplate.index(insertion_tag)

        new_rows = aSection.splitlines()
        for i in range(len(new_rows)):
            self.iLoadedTemplate.insert(insertion_pos + 1 + i, new_rows[i])


    # get_cr_txt
    #   returns a mht row for the cr
    #
    def get_cr_txt(self, aCr_id, aCr_head, aCr_ftr, aCr_baseline):

        cr_id = aCr_id
        cr_head = aCr_head
        cr_ftr = aCr_ftr.replace(';', '&#59;').replace('=', '&#61;')
        cr_baseline = aCr_baseline

        cr_section_start = self.iLoadedTemplate.index("SECTION_9_1_TEMPLATE_START")
        cr_section_end = self.iLoadedTemplate.index("SECTION_9_1_TEMPLATE_END")
        cr_section = self.iLoadedTemplate[cr_section_start + 1:cr_section_end]

        cr_section_txt = ""
        for aline in cr_section:
            cr_section_txt += aline + "\n"

        cr_section_txt = cr_section_txt.replace("9.1_CR_ID", cr_id)
        cr_section_txt = cr_section_txt.replace("9.1_CR_HEADER", cr_head)
        cr_section_txt = cr_section_txt.replace("9.1_CR_FTR", cr_ftr)
        cr_section_txt = cr_section_txt.replace("9.1_CR_BASELINE", cr_baseline)

        return cr_section_txt


    # insert_component_txt
    #   inserts a mht row for the cr
    #
    def insert_cr_txt(self, aSection):
        insertion_tag = "<!-- CM_INSERT_POINT_SECTION_9_1 -->"
        insertion_pos = self.iLoadedTemplate.index(insertion_tag)

        new_rows = aSection.splitlines()
        i = 0
        while (i < len(new_rows)):
            self.iLoadedTemplate.insert(insertion_pos + 1 + i, new_rows[i])
            i += 1

    def get_task_txt(self, aTask_names_list, aBaseline_name):
        """returns a mht column for the tasks

        :param aTask_names_list:
        :param aBaseline_name:
        :return:
        """
        print(aTask_names_list, aBaseline_name)
        tasks_section_txt = ""
        bl_section_start = self.iLoadedTemplate.index("SECTION_13B_TEMPLATE_START")
        bl_section_end = self.iLoadedTemplate.index("SECTION_13B_TEMPLATE_END")
        bl_section = self.iLoadedTemplate[bl_section_start + 1:bl_section_end]
        for aline in bl_section:
            tasks_section_txt += aline + "\n"
        tasks_section_txt = tasks_section_txt.replace("13.BASELINE", aBaseline_name)

        task_section_start = self.iLoadedTemplate.index("SECTION_13T_TEMPLATE_START")
        task_section_end = self.iLoadedTemplate.index("SECTION_13T_TEMPLATE_END")
        task_section = self.iLoadedTemplate[task_section_start + 1:task_section_end]

        for aTask in aTask_names_list:
            single_task_section = ""
            for aline in task_section:
                single_task_section += aline + "\n"
            single_task_section = single_task_section.replace("13.BASELINE_TASK", aTask)
            tasks_section_txt += single_task_section

        return tasks_section_txt

    # update_rel_link
    #   update the link to release documentation
    #
    def update_rel_link(self, aBaseline_name, aLink, aInsertion_tag):
        insertion_pos = self.iLoadedTemplate.index(aInsertion_tag)
        ltrd_pos = insertion_pos + 2
        rbn_pos = insertion_pos + 4
        self.iLoadedTemplate[ltrd_pos] = self.iLoadedTemplate[ltrd_pos].replace("LINK_TO_RELEASE_DOCUMENTATION", aLink)
        self.iLoadedTemplate[rbn_pos] = self.iLoadedTemplate[rbn_pos].replace("RELEASE_BASELINE_NAME", aBaseline_name)
        print("Updating [{0}]: {1}".format(insertion_pos, aLink))

    def insert_section_txt(self, aSection, aInsertion_tag) -> None:
        """inserts a mht section at the specified tag
        """
        insertion_pos = self.iLoadedTemplate.index(aInsertion_tag)
        new_rows = aSection.splitlines()

        for i, row in enumerate(new_rows):
            self.iLoadedTemplate.insert(insertion_pos + 1 + i, row)

    def get_solved_pr_txt(self, aPr_id, aPr_head, aPr_ref):
        """get the list of solved PRs

        """
        print(aPr_id, aPr_head, aPr_ref)
        pr_section = ""
        pr_solved_start = self.iLoadedTemplate.index("SECTION_9_2_TEMPLATE_START")
        pr_solved_end = self.iLoadedTemplate.index("SECTION_9_2_TEMPLATE_END")
        pr_block = self.iLoadedTemplate[pr_solved_start + 1:pr_solved_end]

        for aline in pr_block:
            pr_section += aline + "\n"

        pr_section = pr_section.replace("9.2PR_SOLVED_ID", aPr_id)
        pr_section = pr_section.replace("9.2PR_SOLVED_HEADER", aPr_head)
        pr_section = pr_section.replace("9.2PR_SOLVED_REF", aPr_ref)

        return pr_section

    def get_remaining_pr_txt(self, aPr_id, aPr_head, aPr_status, aPr_severity, aPr_module):
        """
        get the list of remaining PRs
        """
        print(aPr_id, aPr_head, aPr_status, aPr_severity, aPr_module)
        remaining_section = ""
        remaining_start = self.iLoadedTemplate.index("SECTION_10_TEMPLATE_START")
        remaining_end = self.iLoadedTemplate.index("SECTION_10_TEMPLATE_END")
        remaining_block = self.iLoadedTemplate[remaining_start + 1:remaining_end]

        for aline in remaining_block:
            remaining_section += aline + "\n"

        remaining_section = remaining_section.replace("10.PR_ID", aPr_id)
        remaining_section = remaining_section.replace("10.PR_HEADER", aPr_head)
        remaining_section = remaining_section.replace("10.PR_STATUS", aPr_status)
        remaining_section = remaining_section.replace("10.PR_SEVERITY", aPr_severity)
        remaining_section = remaining_section.replace("10.PR_MODULE", aPr_module)

        return remaining_section

    #
    # Add some doc here
    #
    def update_date(self):
        date_tag = '<!-- CM_DATE -->'
        today = datetime.datetime.now().strftime("%m/%d/%Y")
        print("Updating date in document: {0}".format(today))
        # TODO: this is highly inefficient, please filter the self.iLoadedTemplate object
        for i, line in enumerate(self.iLoadedTemplate):
            self.iLoadedTemplate[i] = line.replace(date_tag, today)

    def update_build_configuration(self, build_configuration: dict):
        # CM_INSERT_POINT_SECTION_12
        insertion = "<!-- CM_INSERT_POINT_SECTION_12 -->"

        # Sort by name
        # is build_configuration_x a list?
        build_configuration_x = sorted(build_configuration.items(), key=operator.itemgetter(0))
        for component, flags in reversed(build_configuration_x):
            # print("COMPONENT {0}".format(component))
            header = """<p class=3DMsoNormal align=3Dleft style=3D'margin-top:0cm;margin-right:0cm;
                            margin-bottom:0cm;margin-left:18.0pt;margin-bottom:.0001pt;text-align:left'>
                <span style=3D'mso-bookmark:_Toc130892034'><span style=3D'mso-bookmark:_Toc78360908'>
                    <span lang=3DEN-GB>Build configuration for {0}:</span></span>
                </span>
                </p><p></p>""".format(component)

            text = ""
            for index, flag in flags.items():
                # print("FLAG: {0:2}) {1}".format(index, flag))
                tag_name = flag['name']
                tag_value = flag['value']
                tag_description = flag['description']
                color = 'green' if tag_value.lower() == 'yes' else 'black'

                text += """<p class=3DBody1 style=3D'margin-left:50.2pt;text-indent:-18.0pt;'>
                    <span style=3D'font-family:"Helv","sans-serif"; mso-bidi-font-family:Helv;color:grey'>{2} </span>
                </p>
                <p class=3DBody1 style=3D'margin-left:50.2pt;text-indent:-18.0pt;'>
                    <span style=3D'font-family:"Helv","sans-serif"; mso-bidi-font-family:Helv;color:{3}'>{0}&#61;{1}</span>
                </p>""".format(tag_name, tag_value, tag_description, color)

            self.insert_section_txt(header + text, insertion)

    def update_kpi(self, kpi_list: list) -> None:
        insertion = "<!-- CM_INSERT_POINT_SECTION_11 -->"
        for a_kpi in kpi_list:
            print(a_kpi)

        base = """
            <tr style=3D'mso-yfti-irow:2;mso-yfti-lastrow:yes;height:20.0pt'>
                {name}
                {description}
                {target}
                {actual}
                {comments}
            </tr>
        """
        name_src = r"""<td width=3D70 valign=3Dbottom style=3D'width:41.95pt;{style}'>{span}</td>"""
        desc_src = r"""<td width=3D22 valign=3Dbottom style=3D'width:136.1pt;{style}'>{span}</td>"""
        targ_src = r"""<td width=3D76 valign=3Dbottom style=3D'width:45.4pt;{style}'>{span}</td>"""
        actu_src = r"""<td width=3D76 valign=3Dbottom style=3D'width:45.4pt;{style}'>{span}</td>"""
        comm_src = r"""<td width=3D36 valign=3Dbottom style=3D'width:220.55pt;{style}'>{span}</td>"""
        to_insert = ""

        for a_kpi in kpi_list:
            name = generate_span(name_src, a_kpi.name)
            desc = generate_span(desc_src, a_kpi.description)
            targ = generate_span(targ_src, a_kpi.target)
            actu = generate_span(actu_src, a_kpi.actual)
            comm = generate_span(comm_src, a_kpi.comments)

            to_insert += base.format(name=name, description=desc, target=targ, actual=actu, comments=comm)
        self.insert_section_txt(to_insert, insertion)
