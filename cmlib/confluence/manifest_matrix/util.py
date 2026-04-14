#!/usr/bin/python
"""
# ******************************************************************************
# *
# * (c) 2021-2023 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:    manifest_matrix/util.py
# *
# * Description: Utilities for manifest page generation
# *
# ******************************************************************************
"""
import json
import os
import re

from datetime import datetime

from cmlib.confluence.query import Query
from cmlib.confluence.util import create_page, is_new_content
from cmlib.jenkins.job_config import JobConfigProject, JobConfigProjectEncoder
from cmlib.util.util import header, warning, execute_cmd

ATTACHMENT_NAME = 'data.json'


def create_attachment(handler, page_id):
    """ Submits a dummy attachment to the page referenced by the page_id

    @param handler: Confluence connection
    @param page_id: Numeric value representing an unique page identifier
    :return: Attachment Object
    """

    if not handler:
        handler = Query()

    attachment_query = handler.get_attachment_url(page_id=page_id)
    if not attachment_query.results:
        warning('No attachments are available, lets create the first version')
        attachment_binary = str.encode(json.dumps(JobConfigProject(), cls=JobConfigProjectEncoder))
        initial_form = {
            'file': (ATTACHMENT_NAME, attachment_binary, 'application/json'),
            'comment': 'Initial version',
            'minorEdit': "true",
        }
        response = handler.create_attachment(page_id=page_id, multipart_form_data=initial_form)
        print(response.text)
        # Recalculate the id
        attachment_query = handler.get_attachment_url(page_id=page_id)

    return attachment_query


def upload_attachment(handler, page_id, attachment_id, attachment: JobConfigProject):
    """ Uploads a serializable objects into a json file to a Confluence page

    :param handler: Confluence connection
    :param page_id: Numeric value representing an unique page identifier
    :param attachment_id: Numeric value representing an unique attachment
    :param attachment: Pathname to the image to be uploaded as part of the contents
    :return: None
    """
    if not handler:
        handler = Query()

    attachment_binary = str.encode(json.dumps(attachment, cls=JobConfigProjectEncoder))
    last_updated = datetime.today().strftime("%c")
    form_data = {
        'file': (ATTACHMENT_NAME, attachment_binary, 'application/json'),
        'comment': last_updated,
        'minorEdit': "true",
    }
    response = handler.update_attachment(page_id, attachment_id, form_data)
    print(response.text)


def write_artifactory(confluence_page_title, html_content):
    """
    Uploads a Confluence page HTML content to Artifactory

    :param confluence_page_title: The title of the Confluence page to be uploaded
    :param html_content: The HTML content to be saved and uploaded
    :return: None
    """

    # Remove parentheses or dashes
    confluence_page_title = re.sub(r'[()\[\]-]', '', confluence_page_title)
    confluence_page_title = "_".join(confluence_page_title.split())
    # Dump html content to a file
    html_filename = '{}.html'.format(confluence_page_title)
    with open(html_filename, "w", encoding='utf-8') as html_file:
        html_file.write(html_content)
    # Push to Artifactory
    workspace = os.getcwd()
    lib_path = os.path.join(workspace, 'linux/artifactory.lib')
    cmd = (
        'source {} && upload_artifacts {} confluence {} {}'.format(
            lib_path,
            workspace,
            confluence_page_title,
            html_filename
        )
    )
    execute_cmd(cmd, verbose=True)


def write_confluence(title, html_content, parent_name=None, jenkins_job_projects=None):
    """

    @param title: Name of the Confluence page
    @param html_content: Contents to be normalized an uploaded
    @param parent_name: Page hosting the current page
    @param jenkins_job_projects: Jenkins Projects to be serialized
    @return: page_id, version, confluence_content
    """
    parent_page = parent_name if parent_name else 'Auto-Generated'

    handler = Query()
    attachment_id = None

    print('Updating {}/{}'.format(parent_page, title))
    page_id, version, confluence_content = create_page(handler, title, parent_page)

    # Attachments
    attachments = create_attachment(handler, page_id)
    for attachment in attachments.results:
        attachment_id = attachment.id

    if is_new_content(confluence_content, html_content):
        header('Upload attachment')
        if attachment_id:
            upload_attachment(handler, page_id, attachment_id, jenkins_job_projects)
        else:
            print('No attachments detected')

        # Publish
        handler.update_page(page_id=page_id, title=title, value=html_content, version=version + 1)
    else:
        print('No changes identified during this execution')

    return page_id, version, confluence_content


def map_project_to_release(spread_hooks_config: dict, manifest_dic: dict):
    """ Translates the job config hooks to a format where the entry point is the project

    The idea is to generate a map where we can check by querying the project + revision to which
    release it belongs.

    @param spread_hooks_config: dictionary of release:JenkinsJobConfig
    @param manifest_dic: Contains all the mappings directly from the parsed manifests
    @return: a dictionary with the maps relations
    """
    used_in_release_map = dict()

    for release, jenkins_job_config in spread_hooks_config.items():
        for project, job_config_branches in jenkins_job_config.projects.items():
            if project not in used_in_release_map:
                used_in_release_map.update({project: dict()})

            for revision in job_config_branches.revisions:
                if revision not in used_in_release_map[project]:
                    used_in_release_map[project].update({revision: set()})

    # Fill the values
    for release, manifest in manifest_dic.items():
        for project, entries in manifest.projects.items():
            # Scenario where a manifest does not have a related CI job
            if project not in used_in_release_map:
                continue

            for revision in [entry.revision for entry in entries]:
                # Scenario where a fixed hash is the only reference for CI job
                if revision not in used_in_release_map[project]:
                    continue

                # Finally attach it
                used_in_release_map[project][revision].add(release)

    return used_in_release_map
