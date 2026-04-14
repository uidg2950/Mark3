#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2020 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename: jenkins/parsers.py
# *
# *
# * Description: Utilities to read information from the config.xml
# *
# *****************************************************************************
"""
import re

from cmlib.jenkins.job_config_branch import JobConfigBranches


# Ids for Jenkins parameters
CHOICE_PARAMETER_DEFINITION = 'hudson.model.ChoiceParameterDefinition'
ACCEPTED_PARAMETERS_CLASSES = [
    'hudson.model.StringParameterDefinition',
    CHOICE_PARAMETER_DEFINITION,
]


def parse_release_id(root):
    """

    :param root:
    :return:
    """

    release_id = 'master'
    parameter_name = "RELEASE_ID"
    for parameter_class in ACCEPTED_PARAMETERS_CLASSES:
        for parameter in root.iter(parameter_class):
            project_name = parameter.find('name').text
            # based on parameter_root we need to check for a default value
            if project_name == parameter_name:
                release_id = get_parameter_default_value(parameter)

    return release_id


def parse_gerrit_projects(root):
    """
    There are a number of major categories (properties, builders, etc)
    but as today we only require the 'triggers' section.

    :param root: element 'FlowDefinition'
    :return:
    """

    projects = dict()
    project_root = 'com.sonyericsson.hudson.plugins.gerrit.trigger.hudsontrigger.data.GerritProject'
    for project in root.iter(project_root):
        project_name = get_element_entry(project)

        if project_name:
            branches = get_gerrit_project_branches(project)

            # Confused? this is to match the cmlib.repo.Report format
            project = {project_name: JobConfigBranches(branches)}
            projects.update(project)

    return projects


def get_parameter_default_value(element):
    """

    :param element:
    :return:
    """
    if element.tag == CHOICE_PARAMETER_DEFINITION:
        # The format used by jenkins is as follow:
        # <hudson.model.ChoiceParameterDefinition>
        #           <name>RELEASE_ID</name>
        #           <description></description>
        #           <choices class="java.util.Arrays$ArrayList">
        #             <a class="string-array">
        #               <string>merged</string>
        #             </a>
        #           </choices>
        #         </hudson.model.ChoiceParameterDefinition>
        default_value = element.find('choices').find('a').find('string').text
    else:
        default_value = element.find('defaultValue').text

    return default_value


def parse_periodicity(root):
    """ Based on a XML root look for the TimerTriggers entries and retrieve its text """

    cron_definition = ""
    trigger_root = 'hudson.triggers.TimerTrigger'
    for trigger in root.iter(trigger_root):
        cron_definition = get_element_entry(trigger, key='spec')

    # Remove comments
    comment_pattern = re.compile(r'\s*#')
    cron_definition = [_ for _ in cron_definition.splitlines() if not comment_pattern.match(_)]

    return cron_definition


def get_element_entry(element, key='pattern'):
    """

    :param element:
    :param key:
    :return:
    """
    text = element.find(key).text

    return text if text != 'None' else None


def get_gerrit_project_branches(project, key="pattern"):
    """ Holds a Gerrit Element entry to extract its values

    :param project: Element 'hudsontrigger.data.GerritProject'
    :param key: pattern is the default but strings are also accepted
    :return: List of branches held in the xml job definition
    """
    branches = [b.find(key).text for b in project.find('branches')]

    # Sanitize output to remove None results
    branches = [b for b in branches if b]

    return branches
