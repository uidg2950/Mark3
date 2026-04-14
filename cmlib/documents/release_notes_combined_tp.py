#!/usr/bin/python
# ******************************************************************************
# *
# *   (c) 2013-2026 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:     release_notes_combined_tp.py
# *
# *   Description:  This python provides the classed needed to create a RN document
# *
# *   Revision History:
# *
# *   CR#    Author           Date          Description of Change(s)
# *   -----  -------------    ----------    ------------------------------------------
# *          A. Gutierrez     04/15/2015    init version
# *          A. Quintero      05/08/2015    Adding KPI methods
# *          A. Quintero      06/15/2015    Updating all references beyond section 12
# *          A. Quintero      09/11/2015    Fixes for TP_Dpk#2256 findings
# *          A. Quintero      09/14/2015    Add section 12.3
# *          A. Quintero      09/15/2015    Fixes for TP_Dpk#2261 findings
# *          A. Quintero      11/23/2015    Fixes for TP_Dpk#2702 findings
# *  2993    A. Quintero      12/30/2015    Findings for TP_HIGH_v03.13.00
# *  3424    A. Quintero      01/06/2015    Findings for TP_HIGH_v03.14.00
# *  3631    A. Quintero      02/10/2016    Findings for TP_HIGH_v03.15.00
# ******************************************************************************

import os
import re
import codecs
import html
import calendar

from cmlib.util import DOCDIR_WIN
from cmlib.util.util import separator, debug, warning
from cmlib.jira.util import jira_server

anchord = "<a href=3D'{href}'>{title}</a>"
change_pattern = re.compile(r'^[a-z\/\-\.\#]*(\d+)([/[\d+])*$')

url_gerrit_pattern = re.compile(r'^[htps:]{0,6}//(?:[a-zA-Z]|[0-9]|[$-_@.&+#]|[!*\(\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+/(\d+)[/]?[,]?$')
url_cc_pattern = re.compile(r'^[htp:]{0,5}//(?:[a-zA-Z]|[0-9]|[$-_@.&+#]|[!*\(\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+review:id=(\d+)[/]?$')

url_suffix_pattern = re.compile(r'.*(com|de)$', re.IGNORECASE)
url_port_pattern = re.compile(r'^\d+.')

collab_review_pattern = re.compile(r'.*ui\#review$', re.IGNORECASE)
collab_id_pattern = re.compile(r'^id=\d+.')

cm_tools_version = [["Git", "v2.17.1"],
                    ["Jira", "v10.3.15"],
                    ["Doors Next Gen", "v7.0.3"],
                    ["RQM", "v7.0.3"],
                    ["Gerrit", "2.16.28-RP-1.11.0.2"],
                    ["Code Collaborator", "N/A"],
                    ["Sharepoint", "SharePoint in Microsoft 365"],
                    ["Rhapsody", "v7.0.3"],
                    ["Klocwork", "21.4.0.26"],
                    ["Jenkins", "2.235.5"],
                    ["ATP", "ATP_v3.8.0 (or later)"],
                    ["Confluence", "9.2.12"],
                    ["Artifactory", "7.111.12"]]

ut_tools_version = [["Cmake", "v3.14.0_tp"],
                    ["lcov", "v1.14"],
                    ["Valgrind", "3_14_0_tp"],
                    ["GoogleTest", "release-1.8.1_tp"]]

hw_supplier_comments_nl = "<o:p></o:p></span></span></span></span></p> \
                           <p class=3DMsoNormal><span style=3D'mso-bookmark:_Toc130892034'> \
                           <span style=3D'mso-bookmark:_Toc377115776'><span style=3D'mso-bookmark:_Toc377115774'> \
                           <span style=3D'font-size:8.0pt;mso-bidi-font-size:10.0pt; \
                           mso-ansi-language:EN-US'> "

vuc_hw_nl = "<o:p></o:p></span></span></span></span></p> \
             <p class=3DMsoNormal><span style=3D'mso-bookmark:_Toc130892034'> \
             <span style=3D'mso-bookmark:_Toc377115776'> \
             <span style=3D'mso-bookmark:_Toc377115774'><span \
              style=3D'font-size:8.0pt;mso-bidi-font-size:10.0pt; \
              mso-ansi-language:EN-US'>"
pre_bulletText = "<o:p></o:p></span></span></span></span></p> \
                  <p class=3DMsoNormal><span style=3D'mso-bookmark:_Toc130892034'> \
                  <span style=3D'mso-bookmark:_Toc377115776'><span style=3D'mso-bookmark:_Toc377115774'> \
                  <span style=3D'mso-ansi-language:EN-US'><o:p>&nbsp;</o:p></span></span></span> \
                  </span></p>"
pre_bulletText += "<p class=3DMsoListParagraph style=3D'text-indent:-18.0pt;mso-list:l12 level1 lfo11'> \
                   <span style=3D'mso-bookmark:_Toc130892034'><span style=3D'mso-bookmark:_Toc377115776'> \
                   <span style=3D'mso-bookmark:_Toc377115774'><![if !supportLists]><span style=3D'font-family: \
                   Symbol;mso-fareast-font-family:Symbol;mso-bidi-font-family:Symbol;mso-ansi-language: \
                   EN-US'><span style=3D'mso-list:Ignore'>·<span style=3D'font:7.0pt \"Times New Roman\"'> \
                   &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; \
                   </span></span></span><![endif]></span></span></span>"
post_bulletText = "<span style=3D'mso-bookmark:_Toc130892034'><span style=3D'mso-bookmark:_Toc377115776'> \
                   <span style=3D'mso-bookmark:_Toc377115774'><span style=3D'mso-ansi-language:EN-US'>"

vuc_row = """
<tr style=3D'mso-yfti-irow:1;mso-yfti-lastrow:yes'>
    <td width=3D\"11%\" valign=3Dtop style=3D'width:11.52%;border:solid windowtext 1.0pt;
        border-top:none;mso-border-top-alt:solid windowtext .75pt;mso-border-alt:
        solid windowtext .75pt;padding:0cm 4.25pt 0cm 4.25pt'>
        <p class=3DCell><span style=3D'mso-bookmark:_Toc130892034'><span
           style=3D'mso-bookmark:_Toc377115776'><span style=3D'mso-bookmark:_Toc377115774'><span
           style=3D'font-size:8.0pt;mso-bidi-font-size:10.0pt;mso-ansi-language:EN-US'>VuC Target HW
        <o:p></o:p></span></span></span></span></p>
    </td>
    <span style=3D'mso-bookmark:_Toc130892034'><span style=3D'mso-bookmark:_Toc377115776'><span
          style=3D'mso-bookmark:_Toc377115774'></span></span></span>
    <td width=3D\"72%\" valign=3Dtop style=3D'width:72.9%;border-top:none;border-left:
        none;border-bottom:solid windowtext 1.0pt;border-right:solid windowtext 1.0pt;
        mso-border-top-alt:solid windowtext .75pt;mso-border-left-alt:solid windowtext .75pt;
        mso-border-alt:solid windowtext .75pt;padding:0cm 4.25pt 0cm 4.25pt'>
        <p class=3DMsoNormal><span style=3D'mso-bookmark:_Toc130892034'><span
            style=3D'mso-bookmark:_Toc377115776'><span style=3D'mso-bookmark:_Toc377115774'><span
            style=3D'font-size:8.0pt;mso-bidi-font-size:10.0pt;mso-ansi-language:EN-US'>{vuc_target_hw}
        <o:p></o:p></span></span></span></span></p>
    </td>
    <span style=3D'mso-bookmark:_Toc130892034'><span style=3D'mso-bookmark:_Toc377115776'><span
          style=3D'mso-bookmark:_Toc377115774'></span></span></span>
</tr>
"""

sw_config_row = """
<tr style=3D'mso-yfti-irow:3;mso-yfti-lastrow:{sw_config_last_row};
    height:18.05pt'>
    <td width=3D205 valign=3Dtop style=3D'width:153.65pt;border:solid windowtext 1.0pt;
        border-top:none;mso-border-top-alt:solid windowtext .75pt;mso-border-alt:
        solid windowtext .75pt;padding:0cm 4.25pt 0cm 4.25pt;height:18.05pt'>
        <p class=3DCell><span style=3D'mso-bookmark:_Toc130892034'><span
           style=3D'mso-bookmark:_Toc377115776'><span style=3D'mso-bookmark:_Toc377115774'><span
           style=3D'font-size:8.0pt;mso-bidi-font-size:10.0pt;mso-ansi-language:EN-US'>
           {sw_component_name}
        <o:p></o:p></span></span></span></span></p>
    </td>
    <span style=3D'mso-bookmark:_Toc130892034'><span style=3D'mso-bookmark:_Toc377115776'><span
          style=3D'mso-bookmark:_Toc377115774'></span></span></span>
    <td width=3D181 valign=3Dtop style=3D'width:135.55pt;border-top:none;border-left:
        none;border-bottom:solid windowtext 1.0pt;border-right:solid windowtext 1.0pt;
        mso-border-top-alt:solid windowtext .75pt;mso-border-left-alt:solid windowtext .75pt;
        mso-border-alt:solid windowtext .75pt;padding:0cm 4.25pt 0cm 4.25pt;
        height:18.05pt'>
        <p class=3DCell><span style=3D'mso-bookmark:_Toc130892034'><span
           style=3D'mso-bookmark:_Toc377115776'><span style=3D'mso-bookmark:_Toc377115774'><span
           style=3D'font-size:8.0pt;mso-bidi-font-size:10.0pt;mso-ansi-language:EN-US'>
           {sw_compiler_name_version}
        </span></span></span></span><span
           style=3D'mso-bookmark:_Toc130892034'><span style=3D'mso-bookmark:_Toc377115776'><span
           style=3D'mso-bookmark:_Toc377115774'><span style=3D'mso-bidi-font-family:Arial;
           mso-ansi-language:EN-US'> <o:p></o:p></span></span></span></span></p>
    </td>
    <span style=3D'mso-bookmark:_Toc130892034'><span style=3D'mso-bookmark:_Toc377115776'><span
          style=3D'mso-bookmark:_Toc377115774'></span></span></span>
    <td width=3D210 valign=3Dtop style=3D'width:157.5pt;border-top:none;border-left:
        none;border-bottom:solid windowtext 1.0pt;border-right:solid windowtext 1.0pt;
        mso-border-top-alt:solid windowtext .75pt;mso-border-left-alt:solid windowtext .75pt;
        mso-border-alt:solid windowtext .75pt;padding:0cm 4.25pt 0cm 4.25pt;
        height:18.05pt'>
        <p class=3DCell style=3D'page-break-after:avoid'><span style=3D'mso-bookmark:_Toc130892034'><span
           style=3D'mso-bookmark:_Toc377115776'><span style=3D'font-size:8.0pt;
           mso-bidi-font-size:10.0pt;mso-ansi-language:EN-US'>
           {sw_compiler_vendor}<o:p></o:p></span></span></span></p>
    </td>
    <span style=3D'mso-bookmark:_Toc130892034'><span style=3D'mso-bookmark:
          _Toc377115776'></span></span>
</tr>
"""

platform_component_row = """
<tr style=3D'mso-yfti-irow:1;mso-yfti-lastrow:{platform_component_last_row}'>
    <td width=3D"50%" valign=3Dtop style=3D'width:50.0%;border-top:none;border-left:
        solid windowtext 1.0pt;border-bottom:solid windowtext 1.0pt;
        border-right:solid windowtext 1.0pt;mso-border-top-alt:solid windowtext .5pt;
        mso-border-left-alt:solid windowtext .5pt;mso-border-alt:solid windowtext .5pt;
        padding:0cm 5.4pt 0cm 5.4pt'>
        <span style=3D'mso-bookmark:_Toc130892034'>
        <span style=3D'mso-bookmark:_Toc377115776'></span></span>
        <p class=3DMsoNormal style=3D'margin-right:0cm'>
        <span style=3D'mso-bookmark:_Toc130892034'>
        <span style=3D'mso-ansi-language:EN-US'>
        {platform_component_name}
        <o:p></o:p></span></span></p>
    </td>
    <span style=3D'mso-bookmark:_Toc130892034'></span>
    <td width=3D"50%" valign=3Dtop style=3D'width:50.0%;border-top:none;border-left:none;
        border-bottom:solid windowtext 1.0pt;border-right:solid windowtext 1.0pt;
        mso-border-top-alt:solid windowtext .5pt;mso-border-left-alt:solid windowtext .5pt;
        mso-border-alt:solid windowtext .5pt;padding:0cm 5.4pt 0cm 5.4pt'>
        <span style=3D'mso-bookmark:_Toc130892034'></span>
        <p class=3DMsoNormal style=3D'margin-right:0cm'>
        <span style=3D'mso-bookmark:_Toc130892034'>
        <span style=3D'mso-ansi-language:EN-US'>
        {platform_component_token}
        <o:p>&nbsp;</o:p></span></span></p>
    </td>
    <span style=3D'mso-bookmark:_Toc130892034'></span>
 </tr>
"""

table_structure = """
<table class=3DMsoTableGrid border=3D1 cellspacing=3D0 cellpadding=3D0 width=3D"100%"
    style=3D'width:100.0%;border-collapse:collapse;border:none;
    mso-border-alt:solid windowtext .5pt;mso-yfti-tbllook:1184;
    mso-padding-alt:0cm 5.4pt 0cm 5.4pt'>
    {top_row}
    {content_rows}
</table>"""

tools_version_header = """
<tr style=3D'mso-yfti-irow:0;mso-yfti-firstrow:yes'>
    <td width=3D"25%" valign=3Dtop style=3D'width:25.0%;border:solid windowtext 1.0pt;
        mso-border-alt:solid windowtext .5pt;background:#BFBFBF;mso-background-themecolor:
        background1;mso-background-themeshade:191;padding:0cm 5.4pt 0cm 5.4pt'>
        <p class=3DMsoNormal style=3D'margin-right:0cm'>
        <span style=3D'mso-bookmark:_Toc130892034'>
        <span style=3D'mso-bookmark:_Toc377115776'>
        <span style=3D'mso-bookmark:_Toc416462176'>
        <b style=3D'mso-bidi-font-weight:normal'>
        <span style=3D'font-size:11.0pt;mso-ansi-language:EN-US'>
        Tools
        <o:p></o:p></span></b>
        </span></span></span></p>
    </td>
    <span style=3D'mso-bookmark:_Toc130892034'>
    <span style=3D'mso-bookmark:_Toc377115776'>
    <span style=3D'mso-bookmark:_Toc416462176'>
    </span></span></span>
    <td width=3D"75%" valign=3Dtop style=3D'width:75.0%;border:solid windowtext 1.0pt;
        border-left:none;mso-border-left-alt:solid windowtext .5pt;mso-border-alt:
        solid windowtext .5pt;background:#BFBFBF;mso-background-themecolor:background1;
        mso-background-themeshade:191;padding:0cm 5.4pt 0cm 5.4pt'>
        <p class=3DMsoNormal style=3D'margin-right:0cm'>
        <span style=3D'mso-bookmark:_Toc130892034'>
        <span style=3D'mso-bookmark:_Toc377115776'>
        <span style=3D'mso-bookmark:_Toc416462176'>
        <b style=3D'mso-bidi-font-weight:normal'>
        <span style=3D'font-size:11.0pt;mso-ansi-language: EN-US'>
        Versions
        <o:p></o:p></span></b>
        </span></span></span></p>
    </td>
    <span style=3D'mso-bookmark:_Toc130892034'>
    <span style=3D'mso-bookmark:_Toc377115776'>
    <span style=3D'mso-bookmark:_Toc416462176'>
    </span></span></span>
</tr>
"""

tools_version_row = """
<tr style=3D'mso-yfti-irow:1;mso-yfti-lastrow:{tool_versions_last_row}'>
    <td width=3D"50%" valign=3Dtop style=3D'width:50.0%;border-top:none;
        border-left:solid windowtext 1.0pt;border-bottom:solid windowtext 1.0pt;
        border-right:solid windowtext 1.0pt;mso-border-top-alt:solid windowtext .5pt;
        mso-border-left-alt:solid windowtext .5pt;mso-border-alt:solid windowtext .5pt;
        padding:0cm 5.4pt 0cm 5.4pt'>
        <span style=3D'mso-bookmark:_Toc130892034'>
        <span style=3D'mso-bookmark:_Toc377115776'></span></span>
        <p class=3DMsoNormal style=3D'margin-right:0cm'>
        <span style=3D'mso-bookmark:_Toc130892034'>
        <span style=3D'mso-ansi-language:EN-US'>
        {tool_name}
        <o:p></o:p></span></span></p>
    </td>
    <span style=3D'mso-bookmark:_Toc130892034'></span>
    <td width=3D"50%" valign=3Dtop style=3D'width:50.0%;border-top:none;border-left:none;
        border-bottom:solid windowtext 1.0pt;border-right:solid windowtext 1.0pt;
        mso-border-top-alt:solid windowtext .5pt;mso-border-left-alt:solid windowtext .5pt;
        mso-border-alt:solid windowtext .5pt;padding:0cm 5.4pt 0cm 5.4pt'>
        <span style=3D'mso-bookmark:_Toc130892034'></span>
        <p class=3DMsoNormal style=3D'margin-right:0cm'>
        <span style=3D'mso-bookmark:_Toc130892034'>
        <span style=3D'mso-ansi-language:EN-US'>
        {tool_version}
        <o:p>&nbsp;</o:p></span></span></p>
    </td>
    <span style=3D'mso-bookmark:_Toc130892034'></span>
 </tr>
"""

repo_sync_code = """
<p class=3DBody1 style=3D'margin-left:35.5pt'><span
style=3D'mso-bookmark:_Toc130892034'><span
style=3D'mso-bookmark:_Toc377115776'><span
style=3D'mso-bookmark:_Toc377115774'>$ <span
class=3DGramE>repo</span> sync</span></span></span></p>
"""

make_code = """
<p class=3DBody1 style=3D'margin-left:35.5pt'><span style=3D'mso-bookmark:_=
Toc130892034'><span
style=3D'mso-bookmark:_Toc377115776'><span style=3D'mso-bookmark:_Toc377115=
774'>$
make {cas_target_hw}</span></span></span></p>
"""

tvip_flashing_bolero = """
<p class=3DBody1 style=3D'margin-left:0cm;text-indent:21.6pt'>
   <span style=3D'mso-bookmark:_Toc130892034'>
   <span style=3D'mso-bookmark:_Toc377115776'>
   <span style=3D'mso-bookmark:_Toc377115774'>Connect a PE Micro
      Multilink and power the module.
   </span></span></span>
</p>

<p class=3DBody1 style=3D'margin-left:0cm;text-indent:21.6pt'>
   <span style=3D'mso-bookmark:_Toc130892034'>
   <span style=3D'mso-bookmark:_Toc377115776'>
   <span style=3D'mso-bookmark:_Toc377115774'>Using PROGPPCNEXUS:
   </span></span></span>
</p>

<p class=3DBody1 style=3D'margin-left:0cm;text-indent:21.6pt'>
   <span style=3D'mso-bookmark:_Toc130892034'>
   <span style=3D'mso-bookmark:_Toc377115776'>
   <span style=3D'mso-bookmark:_Toc377115774'>
   <span style=3D'mso-tab-count:1'></span>Erase D Flash with
      Freescale_MPC5605B_1x32x16k_DFlash.PCP
   </span></span></span>
</p>

<p class=3DBody1 style=3D'margin-left:0cm;text-indent:21.6pt'>
   <span style=3D'mso-bookmark:_Toc130892034'>
   <span style=3D'mso-bookmark:_Toc377115776'>
   <span style=3D'mso-bookmark:_Toc377115774'>
   <span style=3D'mso-tab-count:1'></span>Erase C Flash with
      Freescale_MPC5605B_1x32x192k_CFlash.PCP
   </span></span></span>
</p>

<p class=3DBody1 style=3D'margin-left:0cm;text-indent:21.6pt'>
   <span style=3D'mso-bookmark:_Toc130892034'>
   <span style=3D'mso-bookmark:_Toc377115776'>
   <span style=3D'mso-bookmark:_Toc377115774'>
   <span style=3D'mso-tab-count:1'></span>Program the file
      VuC_full_image.s19 with Freescale_MPC5605B_1x32x192k_CFlash.PCP
   </span></span></span>
</p>
"""

tvip_flashing_rh850 = """
<p class=3DBody1 style=3D'margin-left:0cm;text-indent:21.6pt'>
   <span style=3D'mso-bookmark:_Toc130892034'>
   <span style=3D'mso-bookmark:_Toc377115776'>
   <span style=3D'mso-bookmark:_Toc377115774'>
     {anchord}
   </span></span></span>
</p>
"""

sbl_html = """
<p class=3DMsoNormal><span style=3D'mso-bookmark:_Toc130892034'><span
style=3D'mso-bookmark:_Toc377115776'><span style=3D'mso-bookmark:_Toc377115=
774'><span
style=3D'mso-ansi-language:EN-US'>For information on the <span class=3DSpel=
lE>sbl</span>
file to load, please refer to: </span></span></span></span>
{}
<span style=3D'mso-bookmark:_Toc130892034'>
<span style=3D'mso-bookmark:_Toc377115776'><span
style=3D'mso-bookmark:_Toc377115774'><span style=3D'mso-ansi-language:EN-US=
'><o:p></o:p></span></span></span></span></p>
"""

sw_config_app_row = """
<tr style=3D'mso-yfti-irow:1;mso-yfti-lastrow:{sw_config_last_row};
    height:18.05pt'>
    <td width=3D205 valign=3Dtop style=3D'width:153.65pt;border:solid windowtext 1.0pt;
        border-top:none;mso-border-top-alt:solid windowtext .75pt;mso-border-alt:
        solid windowtext .75pt;padding:0cm 4.25pt 0cm 4.25pt;height:18.05pt'>
        <p class=3DCell><span style=3D'mso-bookmark:_Toc130892034'><span
           style=3D'mso-bookmark:_Toc377115776'><span style=3D'mso-bookmark:_Toc377115774'><span
           style=3D'font-size:8.0pt;mso-bidi-font-size:10.0pt;mso-ansi-language:EN-US'>
           {sw_component_name}
        <o:p></o:p></span></span></span></span></p>
    </td>
    <span style=3D'mso-bookmark:_Toc130892034'><span style=3D'mso-bookmark:_Toc377115776'><span
          style=3D'mso-bookmark:_Toc377115774'></span></span></span>
    <td width=3D181 valign=3Dtop style=3D'width:135.55pt;border-top:none;border-left:
        none;border-bottom:solid windowtext 1.0pt;border-right:solid windowtext 1.0pt;
        mso-border-top-alt:solid windowtext .75pt;mso-border-left-alt:solid windowtext .75pt;
        mso-border-alt:solid windowtext .75pt;padding:0cm 4.25pt 0cm 4.25pt;
        height:18.05pt'>
        <p class=3DCell><span style=3D'mso-bookmark:_Toc130892034'><span
           style=3D'mso-bookmark:_Toc377115776'><span style=3D'mso-bookmark:_Toc377115774'><span
           style=3D'font-size:8.0pt;mso-bidi-font-size:10.0pt;mso-ansi-language:EN-US'>
           {sw_compiler_name_version}
        </span></span></span></span><span
           style=3D'mso-bookmark:_Toc130892034'><span style=3D'mso-bookmark:_Toc377115776'><span
           style=3D'mso-bookmark:_Toc377115774'><span style=3D'mso-bidi-font-family:Arial;
           mso-ansi-language:EN-US'> <o:p></o:p></span></span></span></span></p>
    </td>
    <span style=3D'mso-bookmark:_Toc130892034'><span style=3D'mso-bookmark:_Toc377115776'><span
          style=3D'mso-bookmark:_Toc377115774'></span></span></span>
    <td width=3D210 valign=3Dtop style=3D'width:157.5pt;border-top:none;border-left:
        none;border-bottom:solid windowtext 1.0pt;border-right:solid windowtext 1.0pt;
        mso-border-top-alt:solid windowtext .75pt;mso-border-left-alt:solid windowtext .75pt;
        mso-border-alt:solid windowtext .75pt;padding:0cm 4.25pt 0cm 4.25pt;
        height:18.05pt'>
        <p class=3DCell style=3D'page-break-after:avoid'><span style=3D'mso-bookmark:_Toc130892034'><span
           style=3D'mso-bookmark:_Toc377115776'><span style=3D'font-size:8.0pt;
           mso-bidi-font-size:10.0pt;mso-ansi-language:EN-US'>
           {sw_compiler_vendor}<o:p></o:p></span></span></span></p>
    </td>
    <span style=3D'mso-bookmark:_Toc130892034'><span style=3D'mso-bookmark:
          _Toc377115776'></span></span>
</tr>
"""

tbd_txt = """
<p class=3DBody1 style=3D'margin-left:35.5pt'>
   <span style=3D'mso-bookmark:_Toc130892034'>
   <span style=3D'mso-bookmark:_Toc377115776'>
   <span style=3D'mso-bookmark:_Toc377115774'>
      TBD
   </span></span></span></p>
"""
not_support_txt = """
<p class=3DBody1 style=3D'margin-left:35.5pt'>
   <span style=3D'mso-bookmark:_Toc130892034'>
   <span style=3D'mso-bookmark:_Toc377115776'>
   <span style=3D'mso-bookmark:_Toc377115774'>
      NA
   </span></span></span></p>
"""
api_version_code = """
<p class=3DMsoNormal align=3Dleft style=3D'margin-top:0cm;margin-right:0cm;
margin-bottom:4.0pt;margin-left:14.4pt;text-align:left'>
<span style=3D'mso-bookmark:_Toc130892034'><span
style=3D'mso-bookmark:_Toc377115776'><span
style=3D'mso-bookmark:_Toc377115774'><span
style=3D'mso-bookmark:_Toc416462149'><span
style=3D'mso-ansi-language:EN-US'>API {component} VERSION:
</span></span></span></span></span>
<span style=3D'mso-bookmark:_Toc130892034'><span
style=3D'mso-bookmark:_Toc377115776'><span
style=3D'mso-bookmark:_Toc377115774'><span
style=3D'mso-bookmark:_Toc416462149'><span
style=3D'font-size:11.0pt;mso-bidi-font-size:10.0pt;
mso-bidi-font-family:Arial;mso-ansi-language:EN-US'><b>{version}</b>
</span></span></span></span></span></p>
"""

api_version_separator = """
<p class=3DMsoNormal align=3Dleft style=3D'margin-top:0cm;margin-right:0cm;
margin-bottom:4.0pt;margin-left:14.4pt;text-align:left'><span
style=3D'mso-bookmark:_Toc130892034'><span
style=3D'mso-bookmark:_Toc377115776'><span
style=3D'mso-bookmark:_Toc377115774'><span
style=3D'mso-bookmark:_Toc416462149'><span
style=3D'mso-ansi-language:EN-US'>
<o:p>&nbsp;</o:p></span></span></span></span></span></p>
"""

defects_disclaimer_code = """
<p class=3DBody1 style=3D'margin-left:50.2pt'><span style=3D'mso-bookmark:_=
Toc130892034'><span
style=3D'mso-bookmark:_Toc377115776'><span style=3D'mso-bookmark:_Toc377115=
774'><span
style=3D'mso-bookmark:_Toc377115777'>
<o:p>&nbsp;</o:p></span></span></span></span></p>

<p class=3DBody1 style=3D'margin-left:50.2pt'><span style=3D'mso-bookmark:_=
Toc130892034'><span
style=3D'mso-bookmark:_Toc377115776'><span style=3D'mso-bookmark:_Toc377115=
774'><span
style=3D'mso-bookmark:_Toc377115777'><b>Disclaimer:</b>
Some defects from HAL may be listed.
This will be fixed later.</span></span></span></span></p>
"""

modem_config_manager_html = """
<p class=3DMsoNormal><span style=3D'mso-bookmark:_Toc130892034'><span
style=3D'mso-bookmark:_Toc377115776'><span style=3D'mso-bookmark:_Toc377115=
774'><span
style=3D'mso-ansi-language:EN-US'>For information on the <span class=3DSpel=
lE>Modem Configuration Manager</span>
please refer to: </span></span></span></span>
{}
<span style=3D'mso-bookmark:_Toc130892034'>
<span style=3D'mso-bookmark:_Toc377115776'><span
style=3D'mso-bookmark:_Toc377115774'><span style=3D'mso-ansi-language:EN-US=
'><o:p></o:p></span></span></span></span></p>
"""

pdp_profiles_html = """
<p class=3DMsoNormal><span style=3D'mso-bookmark:_Toc130892034'><span
style=3D'mso-bookmark:_Toc377115776'><span style=3D'mso-bookmark:_Toc377115=
774'><span
style=3D'mso-ansi-language:EN-US'>For information on the <span class=3DSpel=
lE>PDP Profiles (APNs)</span>
please refer to: </span></span></span></span>
{}
<span style=3D'mso-bookmark:_Toc130892034'>
<span style=3D'mso-bookmark:_Toc377115776'><span
style=3D'mso-bookmark:_Toc377115774'><span style=3D'mso-ansi-language:EN-US=
'><o:p></o:p></span></span></span></span></p>
"""

ubuntu16_text = "The instructions in this chapter must be performed using an Ubuntu 16 Container."

ubuntu18_text = "For OTP versions after \"{line}.1.18.54\", the instructions in this chapter \
    must be performed using an Ubuntu 18 Container, and versions prior to \"{line}.1.18.52\" must\
    use Ubuntu 16. For more details, please refer to: {link}"

rrr_verdict_template = """
<p class=3DMsoNormal align=3Dleft style=3D'margin-top:0cm;margin-right:0cm;
margin-bottom:4.0pt;margin-left:0cm;text-align:left'>
<span style=3D'mso-bookmark:_Toc130892034'><span
style=3D'mso-bookmark:_Toc377115776'><span
style=3D'mso-bookmark:_Toc377115774'><span
style=3D'mso-bookmark:_Toc416462149'><span
style=3D'font-size:11.0pt;mso-bidi-font-size:11.0pt;
mso-bidi-font-family:Arial;mso-ansi-language:EN-US'>RRR Result:
</span></span></span></span></span>
<span style=3D'mso-bookmark:_Toc130892034'><span
style=3D'mso-bookmark:_Toc377115776'><span
style=3D'mso-bookmark:_Toc377115774'><span
style=3D'mso-bookmark:_Toc416462149'><span
style=3D'font-size:11.0pt;mso-bidi-font-size:11.0pt;
mso-bidi-font-family:Arial;mso-ansi-language:EN-US'<b> {rrr_verdict}</b>
</span></span></span></span></span>
<span style=3D'mso-bookmark:_Toc130892034'><span
style=3D'mso-bookmark:_Toc377115776'><span
style=3D'mso-bookmark:_Toc377115774'><span
style=3D'mso-bookmark:_Toc416462149'><span
style=3D'font-size:11.0pt;mso-bidi-font-size:11.0pt;
mso-bidi-font-family:Arial;mso-ansi-language:EN-US'> (see Details in {rrr_page_anchord})
</span></span></span></span></span></p>
"""

rrr_known_issues_template = """
<p class=3DMsoNormal align=3Dleft style=3D'margin-top:0cm;margin-right:0cm;
margin-bottom:4.0pt;margin-left:0cm;text-align:left'>
<span style=3D'mso-bookmark:_Toc130892034'><span
style=3D'mso-bookmark:_Toc377115776'><span
style=3D'mso-bookmark:_Toc377115774'><span
style=3D'mso-bookmark:_Toc416462149'><span
style=3D'font-size:11.0pt;mso-bidi-font-size:11.0pt;
mso-bidi-font-family:Arial;mso-ansi-language:EN-US'>Blockers:
</span></span></span></span></span></p>
{issues}
"""

rrr_blocker_template = """
<p class=3DMsoNormal align=3Dleft style=3D'margin-top:0cm;margin-right:0cm;
margin-bottom:4.0pt;margin-left:1.0cm;text-align:left'>
<span style=3D'mso-bookmark:_Toc130892034'><span
style=3D'mso-bookmark:_Toc377115776'><span
style=3D'mso-bookmark:_Toc377115774'><span
style=3D'mso-bookmark:_Toc416462149'><span
style=3D'font-size:11.0pt;mso-bidi-font-size:11.0pt;
mso-bidi-font-family:Arial;mso-ansi-language:EN-US'>- {ticket}
</span></span></span></span></span></p>
"""

ticket_url_base = "{server}/browse/{ticket_id}"

def get_rrr_issue_list_text(ticket_list):
    """
    Function to generate the list of blockers to
    be inserted into rrr_known_issues_template

    :param ticket_list: list
    :return:            string
    """
    issue_list = ""
    for ticket in ticket_list:
        ticket_anchord = generate_anchord(ticket_url_base.format(server=jira_server, ticket_id=ticket))
        issue_list += rrr_blocker_template.format(ticket=ticket_anchord)
    return issue_list

def parse_review(review):
    for token in separator.split(review):
        match = change_pattern.match(token)
        if match:
            return match, match.group(1)
    return None, review

def parse_collaborator_review(review, previous_review):
    review_string_pattern = re.compile(r'review\D*$', re.IGNORECASE) #matches only if the previous string is review
    review_pattern = re.compile(r'\D+(\d+)$') #matches number at the end
    if review_string_pattern.match(previous_review):
        match = review_pattern.match(review)
        if match:
            return match, match.group(1)
    else:
        review_pattern = re.compile(r'review[\D]*(\d+)$', re.IGNORECASE)
        match = review_pattern.match(review)
        if match:
            return match, match.group(1)
    return None, review

def get_last_number(theUrl):
    number_pattern = re.compile(r'\d+')
    numbers_found = number_pattern.findall(theUrl)
    review = numbers_found[-1]
    return review

def parse_collaborator_url(search_url):
    match = url_cc_pattern.match(search_url)
    if match:
        return match, get_last_number(match.group())
    return None, search_url

def parse_gerrit_url(search_url):
    match = url_gerrit_pattern.match(search_url)
    if match:
        return match, get_last_number(match.group())
    return None, search_url

def generate_anchord(href, title=None):
    if not title:
        title = href.split('/')[-1]
    return anchord.format(href=href, title=title)

def generate_images_from_otp(text, bulletText=None):
    if not bulletText:
        return text
    else:
        return text + pre_bulletText + bulletText + post_bulletText

def generate_hw_supplier_comments(text):
    return text.replace("\n", hw_supplier_comments_nl)

def generate_vuc_info (vuc_target_hw):
    vuc_target_hw = vuc_target_hw.replace("\n",vuc_hw_nl)
    return vuc_row.format(vuc_target_hw=vuc_target_hw)

def generate_sw_config_row (component_name,compiler_name_version,compiler_vendor,lastrow="no"):
    component_name = html.escape(component_name)
    compiler_name_version = html.escape(compiler_name_version)
    compiler_vendor = html.escape(compiler_vendor)
    return sw_config_row.format(sw_component_name=component_name,sw_compiler_name_version=compiler_name_version,
           sw_compiler_vendor=compiler_vendor,sw_config_last_row=lastrow)

def generate_platform_component_row(component_name, last_row="no"):
    component_text = "TEXT.{}".format(component_name)
    return platform_component_row.format(platform_component_name=component_name,
                                         platform_component_last_row=last_row,
                                         platform_component_token=component_text)

def fill_row_content(rows, component_list, component_text):
    for component_name in component_list:
        token = "TEXT.{}".format(component_name)
        rows = rows.replace(token, component_text[component_name])
    return rows

def generate_tools_version_table(tools_version):
    """
    Function to generate the tables to display the Tools Versions

    :param tools_version: list (example: cm_tools_version)
    """
    tools_version_table = ""
    for tool in tools_version:
        last_row = "yes" if tool == tools_version[-1] else "no"
        tools_version_table += tools_version_row.format(tool_versions_last_row=last_row,
                                                       tool_name=tool[0],
                                                       tool_version=tool[1])
    return table_structure.format(top_row=tools_version_header,
                                  content_rows=tools_version_table)

def fill_row_content_framework(rows, component_text):
    return  rows.replace("TEXT.OTP", component_text)

def generate_sbl_info(sbl_link):
    sbl_code = ""
    if sbl_link:
        sbl_code = sbl_html.format(sbl_link)

    return sbl_code

def generate_sw_config_app_row (component_name,compiler_name_version,compiler_vendor,lastrow="no"):
    component_name = html.escape(component_name)
    compiler_name_version = html.escape(compiler_name_version)
    compiler_vendor = html.escape(compiler_vendor)
    return sw_config_app_row.format(sw_component_name=component_name,sw_compiler_name_version=compiler_name_version,
                                    sw_compiler_vendor=compiler_vendor,sw_config_last_row=lastrow)

def get_month(baseline):
    yearmonth = baseline.split("_")[-1]
    if len(yearmonth) != 4:
        #year_month should be 4 characters: 2 for year and 2 for month
        return None
    month = yearmonth[-2:] #last 2 characters for month
    month_nbr = int(month)
    year = yearmonth[:2] #First 2 characters for year
    year_nbr = int(year)
    #Month is delayed by one, e.g. 12 is January
    #if (year_nbr < 17) and (month_nbr<12):
    if month_nbr<12:
        month_nbr = month_nbr + 1
    else:
        month_nbr = 1

    if (month_nbr > 12 ) or (month_nbr < 1):
        month_nbr = 1 #If month out of range, default January
    month =  calendar.month_name[month_nbr]
    return month

def generate_modem_config_manager(config_link):
    modem_config = ""
    if config_link:
        modem_config = modem_config_manager_html.format(config_link)
    return modem_config

def generate_pdp_profiles(apns_link):
    pdp_profile = ""
    if apns_link:
        pdp_profile = pdp_profiles_html.format(apns_link)
    return pdp_profile

class tp_rn_doc:
    """class for an object to handle the rn documentation for TP"""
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

        publish_location = aFileName.replace('/', '\\')  # TODO: add validation [if 'http' in publish_location]
        publish_location = publish_location.replace(r'\u01\app\jenkins\documents', r'{}'.format(DOCDIR_WIN))
        print("Document saved to: {0}".format(publish_location))

    def get_included_txt(self, a_id, a_head, a_status, a_review, a_baseline, row_color=None, severity=None, section="Epic"):
        """
        returns a mht row for the given section

        valid sections: see param section

        :param a_id: (string) ticket id, e.g. "TP-29114"
        :param a_head: (string) ticket summary, e.g.: "PLF : Domain Specific removal of system calls and execv usage for AIVC-8668 Epic"
        :param a_status: (string) ticket status, e.g. "New"
        :param a_review: (string) hyperlinks for the reviews corresponding to that ticket, e.g. "<a href=3D'https://buic-scm-dpk.automotive-wan.com:8443/761826/'>761826</a>"
        :param a_baseline: (string) baseline(s) where that ticket has been implemented, e.g. "otp-mdm9x28-2.40.3.0"
        :param row_color: (string) color of the status cell e.g. "red"
        :param severity: (string) Severity of the ticket (used only for Defects, e.g. "A-Severe"
        :param section: (string) section where the ticket will be inserted into.
                        valid sections:
                        Epic, Defect, Story, Subtask
        """

        section_txt = ""
        debug("{}, {}, {}, {} {}, {}, {}".format(a_id, a_head, a_status, a_review, a_baseline, row_color, severity))

        if section ==  "Epic":
            section_insert_point = "<!-- CM_INSERT_POINT_SECTION_9.1 -->"
            section_template_start = "SECTION_9.1_TEMPLATE_START"
            section_template_end = "SECTION_9.1_TEMPLATE_END"
            section_status_color_tag = "9.1.CR_STATUS_COLOR"
            section_id_tag = "9.1.CR_ID"
            section_header_tag = "9.1.CR_HEADER"
            section_status_tag = "9.1.CR_STATUS"
            section_review_tag = "9.1.CR_REVIEW"
            section_severity_tag = None
            section_baseline_tag = "9.1.CR_BASELINE"
        elif section ==  "Defect":
            section_insert_point = "<!-- CM_INSERT_POINT_SECTION_9.2 -->"
            section_template_start = "SECTION_9.2_TEMPLATE_START"
            section_template_end = "SECTION_9.2_TEMPLATE_END"
            section_status_color_tag = "9.2.DEFECT_STATUS_COLOR"
            section_id_tag = "9.2.DEFECT_ID"
            section_header_tag = "9.2.DEFECT_HEADER"
            section_status_tag = "9.2.DEFECT_STATUS"
            section_review_tag = "9.2.DEFECT_REVIEW"
            section_severity_tag = "9.2.DEFECT_SEVERITY"
            section_baseline_tag = "9.2.DEFECT_BASELINE"
        else:
            warning("Section {} not valid!".format(section), error=True)
            return section_txt

        if section_insert_point and section_insert_point in self.iLoadedTemplate:
            section_start = self.iLoadedTemplate.index(section_template_start)
            section_end = self.iLoadedTemplate.index(section_template_end)

            section = self.iLoadedTemplate[section_start + 1:section_end]

            for aline in section:
                section_txt += aline + "\n"

            # fill with color if available
            status_color = 'background:{}'.format(row_color) if row_color else ''
            section_txt = section_txt.replace(section_status_color_tag, status_color)

            section_txt = section_txt.replace(section_id_tag, a_id)
            section_txt = section_txt.replace(section_header_tag, a_head)
            section_txt = section_txt.replace(section_status_tag, a_status)
            section_txt = section_txt.replace(section_review_tag, a_review)
            if section_severity_tag:
                section_txt = section_txt.replace(section_severity_tag, str(severity))
            section_txt = section_txt.replace(section_baseline_tag, a_baseline)

        else:
            warning("Section {} tag '{}' not found in template or invalid!".format(section, section_insert_point), error=True)

        return section_txt


    def get_new_defect_txt(self, defect_id, defect_head, defect_status, defect_severity, defect_create_time, defect_platform_module_version):
        '''returns a mht row for the pr

        :param defect_id:
        :param defect_head:
        :param defect_status:
        :param defect_severity:
        :param defect_create_time:
        :param defect_platform_module_version:
        :return:
        '''
        defect_section_txt = ""

        if ("<!-- CM_INSERT_POINT_SECTION_10 -->" in self.iLoadedTemplate):
            defect_section_start = self.iLoadedTemplate.index("SECTION_10_TEMPLATE_START")
            defect_section_end = self.iLoadedTemplate.index("SECTION_10_TEMPLATE_END")
            defect_section = self.iLoadedTemplate[defect_section_start + 1:defect_section_end]

            for aline in defect_section:
                defect_section_txt += aline + "\n"

            defect_section_txt = defect_section_txt.replace("10.NEW_ID", defect_id)
            defect_section_txt = defect_section_txt.replace("10.NEW_HEADER", defect_head)
            defect_section_txt = defect_section_txt.replace("10.NEW_STATUS", defect_status)
            defect_section_txt = defect_section_txt.replace("10.NEW_SEVERITY", defect_severity)
            defect_section_txt = defect_section_txt.replace("10.NEW_CREATE_TIME", defect_create_time)
            defect_section_txt = defect_section_txt.replace("10.NEW_PLATFORM_MODULE_VERSION", defect_platform_module_version)
        else:
            print("No such section")

        return defect_section_txt


    def get_open_defect_txt(self, defect_id, defect_head, defect_status, defect_severity,
                            defect_platform_module_version):
        """returns a mht row for the pr

        :param defect_id:
        :param defect_head:
        :param defect_status:
        :param defect_severity:
        :param defect_platform_module_version:
        :return:
        """
        defect_section_txt = ""

        if "<!-- CM_INSERT_POINT_SECTION_11.1 -->" in self.iLoadedTemplate:
            defect_section_start = self.iLoadedTemplate.index("SECTION_11_TEMPLATE_START")
            defect_section_end = self.iLoadedTemplate.index("SECTION_11_TEMPLATE_END")
            defect_section = self.iLoadedTemplate[defect_section_start + 1:defect_section_end]

            for aline in defect_section:
                defect_section_txt += aline + "\n"

            defect_section_txt = defect_section_txt.replace("11.REMAIN_ID", defect_id)
            defect_section_txt = defect_section_txt.replace("11.REMAIN_HEADER", defect_head)
            defect_section_txt = defect_section_txt.replace("11.REMAIN_STATUS", defect_status)
            defect_section_txt = defect_section_txt.replace("11.REMAIN_SEVERITY", defect_severity)
            defect_section_txt = defect_section_txt.replace("11.REMAIN_PLATFORM_MODULE_VERSION", defect_platform_module_version)
        else:
            print("No such section")

        return defect_section_txt

    def get_open_customer_txt(self, aCr_id, aCr_head, aCr_status, aCr_severity):
        debug("{}, {}, {}, {}".format(aCr_id, aCr_head, aCr_status, aCr_severity))
        """returns a mht row for the pr

        :param aCr_id:
        :param aCr_head:
        :param aCr_status:
        :param aCr_severity:
        :param aCr_reference:
        :return:
        """
        cr_section_txt = ''

        if '<!-- CM_INSERT_POINT_SECTION_12.3 -->' in self.iLoadedTemplate:
            cr_section_start = self.iLoadedTemplate.index(
                'SECTION_12.3_TEMPLATE_START')
            cr_section_end = self.iLoadedTemplate.index('SECTION_12.3_TEMPLATE_END')
            cr_section = self.iLoadedTemplate[cr_section_start + 1:cr_section_end]

            for aline in cr_section:
                cr_section_txt += aline + '\n'

            cr_section_txt = cr_section_txt.replace('12.3.DEFECT_ID', aCr_id)
            cr_section_txt = cr_section_txt.replace('12.3.DEFECT_DESCRIPTION', aCr_head)
            cr_section_txt = cr_section_txt.replace('12.3.DEFECT_STATUS', aCr_status)
            cr_section_txt = cr_section_txt.replace('12.3.DEFECT_SEVERITY', aCr_severity)
        else:
            print('No such section')

        return cr_section_txt

    def get_solved_customer_txt(self, aCr_id, aCr_head, aCr_status,
                                aCr_severity, aCr_later_related):
        debug("{}, {}, {}, {}".format(aCr_id, aCr_head, aCr_status, aCr_severity))
        """returns a mht row for the pr

        :param aCr_id:
        :param aCr_head:
        :param aCr_status:
        :param aCr_severity:
        :param aCr_reference:
        :return:
        """
        cr_section_txt = ''

        if '<!-- CM_INSERT_POINT_SECTION_12.1 -->' in self.iLoadedTemplate:
            cr_section_start = self.iLoadedTemplate.index(
                'SECTION_12.1_TEMPLATE_START')
            cr_section_end = self.iLoadedTemplate.index('SECTION_12.1_TEMPLATE_END')
            cr_section = self.iLoadedTemplate[cr_section_start + 1:cr_section_end]

            for aline in cr_section:
                cr_section_txt += aline + '\n'

            cr_section_txt = cr_section_txt.replace('12.1.DEFECT_ID', aCr_id)
            cr_section_txt = cr_section_txt.replace('12.1.DEFECT_DESCRIPTION', aCr_head)
            cr_section_txt = cr_section_txt.replace('12.1.DEFECT_STATUS', aCr_status)
            cr_section_txt = cr_section_txt.replace('12.1.DEFECT_SEVERITY', aCr_severity)
        else:
            print('No such section')

        return cr_section_txt

    def get_ongoing_customer_txt(self, aCr_id, aCr_head, aCr_status, aCr_severity):
        debug("{}, {}, {}, {}".format(aCr_id, aCr_head, aCr_status, aCr_severity))
        """returns a mht row for the pr

        :param aCr_id:
        :param aCr_head:
        :param aCr_status:
        :param aCr_severity:
        :param aCr_reference:
        :return:
        """
        cr_section_txt = ''

        if '<!-- CM_INSERT_POINT_SECTION_12.3 -->' in self.iLoadedTemplate:
            cr_section_start = self.iLoadedTemplate.index(
                'SECTION_12.3_TEMPLATE_START')
            cr_section_end = self.iLoadedTemplate.index('SECTION_12.3_TEMPLATE_END')
            cr_section = self.iLoadedTemplate[cr_section_start + 1:cr_section_end]

            for aline in cr_section:
                cr_section_txt += aline + '\n'

            cr_section_txt = cr_section_txt.replace('12.3.DEFECT_ID', aCr_id)
            cr_section_txt = cr_section_txt.replace('12.3.DEFECT_DESCRIPTION', aCr_head)
            cr_section_txt = cr_section_txt.replace('12.3.DEFECT_STATUS', aCr_status)
            cr_section_txt = cr_section_txt.replace('12.3.DEFECT_SEVERITY', aCr_severity)
        else:
            print('No such section')

        return cr_section_txt

    def get_division(self, section, header):
        '''

        :param header:
        :return:
        '''

        cr_section_txt = ''
        if section in self.iLoadedTemplate:
            section_number = re.search('SECTION_[\d\.]+', section).group()
            cr_section_start = self.iLoadedTemplate.index(section_number + '_SUB_HEADER_TEMPLATE_START')
            cr_section_end = self.iLoadedTemplate.index(section_number +'_SUB_HEADER_TEMPLATE_END')
            cr_section = self.iLoadedTemplate[cr_section_start + 1:cr_section_end]

            for aline in cr_section:
                cr_section_txt += aline + '\n'

            template_content = section_number + '_SUB_HEADER_TEMPLATE_CONTENT'
            cr_section_txt = cr_section_txt.replace(template_content, header)

        else:
            print('No such section: {}'.format(section))

        return cr_section_txt


    def update_tokens(self, aToken, aText):
        """
        update_tokens
        replaces all occurrences of a token by the indicated text
        """

        # TODO, change search approach
        for i, line in enumerate(self.iLoadedTemplate):
            self.iLoadedTemplate[i] = line.replace(aToken, aText)


    def get_kpi_txt(self, kpi):

        kpi_section_txt = ""

        if "<!-- CM_INSERT_POINT_SECTION_13 -->" in self.iLoadedTemplate:
            kpi_section_start = self.iLoadedTemplate.index("SECTION_13_TEMPLATE_START")
            kpi_section_end = self.iLoadedTemplate.index("SECTION_13_TEMPLATE_END")
            kpi_section = self.iLoadedTemplate[kpi_section_start + 1:kpi_section_end]

            for aline in kpi_section:
                kpi_section_txt += aline + "\n"

            kpi_section_txt = kpi_section_txt.replace("13.KPI_NAME", kpi.name)
            kpi_section_txt = kpi_section_txt.replace("13.KPI_DESCRIPTION", kpi.description)
            kpi_section_txt = kpi_section_txt.replace("13.KPI_TARGET", str(kpi.target))
            kpi_section_txt = kpi_section_txt.replace("13.KPI_ACTUAL", str(kpi.actual))
            kpi_section_txt = kpi_section_txt.replace("13.KPI_COMMENTS", kpi.comments)
        else:
            print("No such section")

        return kpi_section_txt

    def get_fw_only_txt(self):

        fw_only_txt = ""

        if "<!-- CM_INSERT_POINT_FW_ONLY_MSG -->" in self.iLoadedTemplate:
            fw_only_start = self.iLoadedTemplate.index("FRAMEWORK_ONLY_HEADER_TEMPLATE_START")
            fw_only_end = self.iLoadedTemplate.index("FRAMEWORK_ONLY_HEADER_TEMPLATE_END")
            fw_only = self.iLoadedTemplate[fw_only_start + 1:fw_only_end]

            for aline in fw_only:
                fw_only_txt += aline + "\n"
        else:
            print("No such section")

        return fw_only_txt

    def insert_text(self, aSection, aInsertion_tag):
        """inserts a mht row for the cr

        :param aSection:
        :return:
        """

        if aInsertion_tag in self.iLoadedTemplate:
            insertion_pos = self.iLoadedTemplate.index(aInsertion_tag)
            new_rows = aSection.splitlines()
            for i, row in enumerate(new_rows):
                self.iLoadedTemplate.insert(insertion_pos + 1 + i, row)
        else:
            print("No such section: {}".format(aInsertion_tag))

    def remove_section(self, limit_text):
        limit_text_index = [self.iLoadedTemplate.index(i) for i in self.iLoadedTemplate if limit_text in i]
        if len(limit_text_index) == 2:
            del self.iLoadedTemplate[limit_text_index[0]:limit_text_index[1]]
        else:
            print("There aren't '{}' sections".format(limit_text))

    def remove_customer_section(self):
        limit_text = "<!-- REMOVE CUSTOMER EPIC CR/DEFECT SECTION"
        self.remove_section(limit_text)

    def remove_upgrade_modem_sw_section(self):
        limit_text = "<!-- REMOVE UPGRADE MODEM SW ONLY SECTION"
        self.remove_section(limit_text)

    def remove_hw_measurements_text(self):
        limit_text = "<!-- REMOVE HW MEASUREMENTS TEXT"
        self.remove_section(limit_text)

    def remove_sw_component_text(self):
        limit_text = "<!-- REMOVE SW COMPONENT TEXT"
        self.remove_section(limit_text)

    def remove_hw_config_text(self):
        limit_text = "<!-- REMOVE HW CONFIG TEXT"
        self.remove_section(limit_text)

    def remove_sw_config_text(self):
        limit_text = "<!-- REMOVE SW CONFIG TEXT"
        self.remove_section(limit_text)

    def remove_hw_install_text(self):
        limit_text = "<!-- REMOVE HW INSTALLATION TEXT"
        self.remove_section(limit_text)

    def remove_testing_procedure_text(self):
        limit_text = "<!-- REMOVE NAD AND TVIP TESTING TEXT"
        self.remove_section(limit_text)

    def remove_key_performance_text(self):
        limit_text = "<!-- REMOVE KEY PERFORMANCE INDICATORS"
        self.remove_section(limit_text)

    def remove_lte_wiki_text(self):
        limit_text = "<!-- REMOVE LTE WIKI INFO"
        self.remove_section(limit_text)

    def remove_workarounds_text(self):
        limit_text = "<!-- REMOVE WORKAROUNDS INFO"
        self.remove_section(limit_text)

    def remove_workarounds_dash(self):
        limit_text = "<!-- REMOVE WORKAROUNDS DASH"
        self.remove_section(limit_text)

    def remove_hw_usage_text(self):
        limit_text = "<!-- REMOVE HW USAGE"
        self.remove_section(limit_text)

    def remove_at_gmr_cmds_text(self):
        limit_text = "<!-- REMOVE AT+GMR CMDS"
        self.remove_section(limit_text)

    def remove_banner_text(self):
        limit_text = "<!-- REMOVE BANNER"
        self.remove_section(limit_text)

    def remove_lte_nad_row_text(self):
        limit_text = "<!-- REMOVE LTE NAD DOC ROW"
        self.remove_section(limit_text)

    def remove_hw_component_limitations(self):
        limit_text = "<!-- REMOVE HW COMPONENTS LIMITATION ROW"
        self.remove_section(limit_text)

    def remove_hw_integration_rows(self):
        limit_text = "<!-- REMOVE HW INTEGRATION TEXT"
        self.remove_section(limit_text)

    def remove_unsupported_functionality_text(self):
        limit_text = "<!-- REMOVE UNSUPPORTED FUNCTIONALITY TEXT"
        self.remove_section(limit_text)

    def remove_framework_component_row(self):
        limit_text = "<!-- REMOVE FW ONLY COMPONENT"
        self.remove_section(limit_text)

    def remove_framework_build_text(self):
        limit_text = "<!-- REMOVE FRAMEWORK BUILD TEXT"
        self.remove_section(limit_text)

    def remove_tp_bell_baselines_text(self):
        limit_text = "<!-- REMOVE TP_BELL SW VERSIONS"
        self.remove_section(limit_text)

    def remove_tp_high_baselines_text(self):
        limit_text = "<!-- REMOVE TP_HIGH SW VERSIONS"
        self.remove_section(limit_text)

    def remove_fw_baseline_text(self):
        limit_text = "<!-- REMOVE TP_FRAMEWORK SW VERSION"
        self.remove_section(limit_text)

    def remove_toolchain_version_text(self):
        limit_text = "<!-- REMOVE TOOLCHAIN VERSION"
        self.remove_section(limit_text)

    def remove_linux_kernel_version_text(self):
        limit_text = "<!-- REMOVE LINUX KERNEL VERSION"
        self.remove_section(limit_text)

    def remove_middleware_docu_text(self):
        limit_text = "<!-- REMOVE MIDDLEWARE DOCU"
        self.remove_section(limit_text)

    def remove_sw_bell_comp_text(self):
        limit_text = "<!-- REMOVE SW COMP BELL"
        self.remove_section(limit_text)

    def remove_sw_high_comp_text(self):
        limit_text = "<!-- REMOVE SW COMP HIGH"
        self.remove_section(limit_text)

    def remove_external_documents(self):
        limit_text = "<!-- REMOVE EXTERNAL_PACKAGES_INDEX"
        self.remove_section(limit_text)
        limit_text = "<!-- REMOVE EXTERNAL_PACKAGES_SECTION"
        self.remove_section(limit_text)

    def remove_modem_config_manager(self):
        limit_text = "<! -- REMOVE MODEM CONFIGURATION MANAGER"
        self.remove_section(limit_text)

    def remove_pdp_profiles(self):
        limit_text = "<! -- REMOVE PDP PROFILES"
        self.remove_section(limit_text)
