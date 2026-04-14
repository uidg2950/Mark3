#!/usr/bin/python
# *****************************************************************************
# *
# * (c) 2017 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:    jenkins_form_table.py
# *
# * Description:To create html doc to show table which has project name
# *             project description as column
# *
# *****************************************************************************
import os
import sys
from cmlib.gerrit.command import GerritCommand
from xml.dom import minidom


def xmlparse(itemlist):
    for item in itemlist:
        line = item.attributes['name'].value
        if line:
            project_dict[line] = ''

# Command line arguments
workspace = sys.argv[1]
release_id = sys.argv[2]

# Main execution
gerrit_command = GerritCommand()

project_dict = dict()
xml_dir = os.path.join(workspace, '.repo', 'local_manifests')
xml_framework = os.path.join(xml_dir, '20-platform-framework.xml')

if os.path.exists(xml_framework):
    xmldoc = minidom.parse(xml_framework)
    itemlist = xmldoc.getElementsByTagName('project')
    xmlparse(itemlist)

xml_hal = os.path.join(xml_dir, '10-platform-hal.xml')
if os.path.exists(xml_hal):
    xmldoc = minidom.parse(xml_hal)
    itemlist = xmldoc.getElementsByTagName('project')
    xmlparse(itemlist)

for project, content in project_dict.items():
    project_dict[project] = gerrit_command.get_description(project)

html_path = os.path.join(workspace, 'all_packages.html')
with open(html_path, 'w+') as display:
    display.write("<html>\n")
    display.write("<table border =\"1\" style=\"width: 10%\">")
    display.write("<tr><th>Project Name</th><th>Project Description</th><tr>\n")

    for project, description in project_dict.items():
        print('Generating values for: {}'.format(project))
        display.write("<tr>")
        project_name = project
        if project_name.find('p1/package/') != -1:
            project_name = project_name.lstrip('p1/package/')
        if project_name.find('/') != -1:
            sp = project_name.index('/')
            sp = sp + 1
            project_name = project_name[sp:]
        project_description = description
        display.write("<td>" + project_name + "</td>")
        display.write("<td>" + project_description + "</td>")
        display.write("</tr>\n")
    display.write("</table>\n")
    display.write("</html>\n")
    display.close()
