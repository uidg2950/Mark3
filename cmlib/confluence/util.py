#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2016-2024 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename: confluence/util.py
# *
# *
# * Description: Library to handle confluence pages
# *
# *****************************************************************************
"""

import copy
import os
import re
import time
from datetime import datetime
from xml.etree import ElementTree

from cmlib.confluence import CONFLUENCE_HOST, ParentParadoxException
from cmlib.confluence import ConfluenceAlreadyExistException, ConfluencePageNotFound
from cmlib.confluence.query import Query
from cmlib.documents.manifest_report import ManifestReportDocument
from cmlib.jenkins import jenkins_ci_job_pattern, jenkins_ci_jobs_blacklist, \
    gerrit_trigger_coordinates, master_add, master_remove, master_branch
from cmlib.jenkins.job_config import JenkinsJobConfig
from cmlib.jenkins.job_config_branch import JobConfigBranches
from cmlib.jenkins.query import JenkinsAPI
from cmlib.repo.manifest import Manifest
from cmlib.repo.report import Report
from cmlib.repo.util import DEFAULT_BRANCH_PRIORITY
from cmlib.repo.util import filter_live_refs, get_branch_priority_map, get_manifest_file
from cmlib.util import util, docdir
from cmlib.util.manifest import Repository
from cmlib.notification.notify import ReportNotification
from cmlib.util.util import sort_by_architecture, COMMIT_HASH_PATTERN, header, execute_cmd

# Do not split this text, confluence expects it as it is here.
STATUS_MACRO = """
<ac:structured-macro ac:name="status" ac:schema-version="1" ac:macro-id="f282daf4-91e2-45fd-976c-8299a3fa406d"><ac:parameter ac:name="subtle">true</ac:parameter><ac:parameter ac:name="colour">Green</ac:parameter><ac:parameter ac:name="title">{title}</ac:parameter></ac:structured-macro>
"""

USER_MACRO = """<ac:link>
      <ri:user ri:userkey="{userkey}" />
    </ac:link>"""

COMMIT_HASH_SHORT = 13
COMMIT_HASH_LENGTH = 40

MAX_RETRIES = 3
SLEEP_TIME_SECONDS = 5


def filter_jenkins_jobs(handler, blacklist, pattern=jenkins_ci_job_pattern, include_disabled=False):
    """ Based on a RE return a list matching that pattern and not present in the blacklist

    :param handler: Jenkins connection handler
    :param blacklist: Collection of rejected job base names
    :param pattern: RegEX to match the JOB_BASENAME
    :param include_disabled: Boolean to exclude property 'disabled'
    :return: A list based on the handler maps minus the blacklist
    """
    return_value = []

    for name, jobs in handler.job_map.items():

        # Jenkins represent the disabled jobs with an attribute color
        enabled = include_disabled or all(j.get('color', 'unknown') != 'disabled' for j in jobs)

        # If the job matches the pattern and
        if enabled and pattern.match(name) and name not in blacklist:
            return_value.append(name)

    return return_value


def get_jenkins_jobs(jenkins_job_definition, jenkins_job_projects, unmatched_projects,
                     enabled_releases, jenkins_jobs=[], search_pattern=jenkins_ci_job_pattern,
                     blacklist=jenkins_ci_jobs_blacklist):
    """

    :param jenkins_job_definition:
    :param jenkins_job_projects:
    :param unmatched_projects:
    :param enabled_releases:
    :param jenkins_jobs:
    :param search_pattern:
    :param blacklist:
    :return:
    """
    jenkins_query = JenkinsAPI()

    if not jenkins_jobs:
        jenkins_jobs = filter_jenkins_jobs(jenkins_query, blacklist, search_pattern)

    for job_name in jenkins_jobs:
        util.header3(job_name)
        try:
            with JenkinsJobConfig(job_name, jenkins_query) as job_config:
                release_id = job_config.get_release_id()
                job_gerrit_projects = job_config.get_gerrit_projects()

                # Initialize helper dictionaries for configurations
                jenkins_job_definition.update({release_id: job_config})

                # Initialize helper dictionaries
                jenkins_job_projects.update({release_id: job_gerrit_projects})
                unmatched_projects.update({release_id: {}})
                enabled_releases.append(release_id)
        except FileNotFoundError:
            util.warning('Job {} cannot be found'.format(job_name))


def download_manifests():
    """

    :return:
    """

    otp_repo = Repository('otp-manifest', 'p1/project/otp/manifest')
    framework_repo = Repository('otp-framework-manifest', 'p1/project/otp-framework/manifest')
    hal_repo = Repository('otp-hal-manifest', 'p1/project/otp-hal/manifest')
    host_repo = Repository('otp-host-manifest', 'p1/project/otp-host/manifest')
    toolchain_repo = Repository('otp-toolchain-manifest', 'p1/project/otp-toolchain/manifest')
    repositories = [otp_repo, framework_repo, hal_repo, host_repo, toolchain_repo]

    # Get information from project manifest
    for repo in repositories:
        repo.download_manifest()

    return repositories


def generate_html(jenkins_projects, filename):
    """

    :param jenkins_projects:
    :param filename:
    :return:
    """
    job_report = Report(jenkins_projects)
    template_doc = util.find_path(util.cmlib_dir, 'generic_template.html')
    report_document = ManifestReportDocument(template_doc, job_report)
    report_document.insert_table(sort_function=sort_by_architecture)
    html_content = report_document.html_results

    # Save Document
    filename = re.sub(r'[\s\-()]', '_', filename)
    filename = filename + '_{0}.html'
    filename = filename.format(datetime.now().strftime('%y_%m_%d'))
    save_to = os.path.join(docdir, 'continuous_integration_report', filename)
    report_document.save_template(save_to)

    return html_content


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


def write_confluence(title, html_content, parent_page=None):
    """ Uploads html_content to the title page

    :param title: page name
    :param html_content: string containing the content to be uploaded
    :param parent_page: parent page name
    :return:
    """
    if not parent_page:
        parent_page = 'Auto-Generated'

    if title == parent_page:
        raise ParentParadoxException('You cannot be your own parent')

    query = Query()

    print('Updating {}/{}'.format(parent_page, title))
    page_id, version, confluence_content = create_page(query, title, parent_page)

    if is_new_content(confluence_content, html_content):
        query.update_page(page_id=page_id, title=title, value=html_content, version=version + 1)
    else:
        print('No changes identified during this execution')

    return page_id, version, confluence_content


def write_confluence_with_image(title, html_content, parent_name=None, image_name=None):
    """

    @param title: Name of the Confluence page
    @param html_content: Contents to be normalized an uploaded
    @param parent_name: Page hosting the current page
    @param image_name: Image to display in the page
    @return: page_id, version, confluence_content
    """
    parent_page = parent_name if parent_name else 'Auto-Generated'

    handler = Query()
    attachment_id = None

    print('Updating {}/{}'.format(parent_page, title))
    page_id, version, confluence_content = create_page(handler, title, parent_page)

    # Attachments
    attachments = create_attachment_binary(handler, page_id, image_name)
    for attachment in attachments.results:
        attachment_id = attachment.id

    if is_new_content(confluence_content, html_content):
        header('Upload attachment')
        if attachment_id:
            upload_attachment_binary(handler, page_id, attachment_id, image_name)
        else:
            print('No attachments detected')

        # Publish
        handler.update_page(page_id=page_id, title=title, value=html_content, version=version + 1)
    else:
        print('No changes identified during this execution')

    return page_id, version, confluence_content


def rename_page(page_name, new_page_name, parent_page):
    """ Move a page_name to a new_page_name based on the same parent_page preserving page_id """
    util.debug("Renaming '{}' -> '{}'".format(page_name, new_page_name))
    query = Query()
    page_id, version_number, confluence_content = create_page(query, page_name, parent_page)

    # Update with the new title but same id
    query.update_page(page_id, new_page_name, confluence_content, version_number + 1)


def generate_unmatched_text(unmatched_projects):
    """

    :param unmatched_projects:
    """
    unmatched_message_list = []
    unmatched_text_format = '\t{status}\t{project}'
    for branch, projects in unmatched_projects.items():
        if not projects:
            continue
        unmatched_message_list.append('[{release}]'.format(release=branch))
        for project, revision in projects.items():
            status = revision['status']
            manifest_reference = revision['manifest']
            jenkins_reference = revision['jenkins']
            unmatched_text = unmatched_text_format.format(status=status, revision=revision['jenkins'], project=project)
            help_text = ''

            # Append help
            if 'UNMATCHED' in status:
                help_text = ' (expected: {} found: {})'.format(manifest_reference, jenkins_reference)
            elif 'MISSING' in status:
                help_text = ' (expected: {})'.format(manifest_reference)

            unmatched_text = unmatched_text + help_text

            unmatched_message_list.append(unmatched_text)
        unmatched_message_list.append('-' * 100)
    print('\n'.join(unmatched_message_list))

    return unmatched_message_list


def submit_single_manifest(jenkins_job_config):
    """

    :param jenkins_job_config:
    :return:
    """
    util.header3('Submitting manifest for {}'.format(jenkins_job_config.name))
    xml_config_txt = jenkins_job_config.get_config_xml()
    root = ElementTree.fromstring(xml_config_txt)
    output = jenkins_job_config.convert_to_gerrit_plugin()
    for child in root.iter(gerrit_trigger_coordinates):
        gerrit_project_node = child.find('gerritProjects')
        if gerrit_project_node:
            gerrit_project_node.clear()
        else:
            # This forged node needs to be inserted to the main document
            gerrit_project_node = ElementTree.fromstring('<gerritProjects></gerritProjects>')
            child.insert(0, gerrit_project_node)  # Modifying the element in the loop?
        gerrit_project_node.extend(output)
    new_xml_config_txt = util.prettify(root).decode()
    jenkins_job_config.set_config_xml(new_xml_config_txt)


def submit_manifests(unmatched_projects, jenkins_job_projects, manifest_dic, jenkins_job_definition):
    """

    :param unmatched_projects: dictionary containing the jenkins projects to be updated
    :param jenkins_job_projects:
    :param manifest_dic:
    :param jenkins_job_definition:
    :return:
    """
    # Check for the releases which need update
    releases_to_update = [release for release, projects in unmatched_projects.items() if projects]
    jenkins_job_projects_tmp = copy.deepcopy(jenkins_job_projects)

    for release in releases_to_update:
        job_config_project = jenkins_job_projects_tmp.get(release)
        util.header3('Checking for configuration: {}'.format(release))
        for job_config_project_name, job_config_project_obj in job_config_project.projects.items():
            # Revisions from the manifest
            correct_revisions = []
            if job_config_project_name in manifest_dic[release].projects:
                correct_revisions = [element.revision for element in manifest_dic[release].projects[job_config_project_name]]

            # Revisions from jenkins configuration
            revisions = job_config_project_obj.revisions

            for revision in revisions:
                if re.match(r"\[[^\]]+\]", revision):
                    if 'MISSING' in revision:
                        print('Adding missing project {} {}'.format(job_config_project_name, revision))
                    elif 'UNMATCHED' in revision:
                        print('{} revision changed {} -> {}'.format(job_config_project_name, revision, correct_revisions))
                    else:
                        util.warning("Unknown state of project {}".format(job_config_project_name))
                elif re.match(r"\([^)]+\)", revision):
                    plain_revision = re.sub(r'[()]', '', revision)  # Remove 'covered' symbols
                    # Remove only the conflicting revision
                    # Since we have abbreviated versions for SHA1 go for the closest match
                    correct_revisions = [cr for cr in correct_revisions if not re.search(plain_revision, cr)]
                    print('Removing covered revision {} {}'.format(job_config_project_name, revision))

            if correct_revisions:
                print('Adding project {} {}'.format(job_config_project_name, correct_revisions))
                jenkins_job_projects[release].projects.update({job_config_project_name: JobConfigBranches(correct_revisions)})
            else:
                print('Removing project {}'.format(job_config_project_name))
                del jenkins_job_projects[release].projects[job_config_project_name]

        # once we're finish fixing the references get the actual configuration
        submit_single_manifest(jenkins_job_definition[release])
    del jenkins_job_projects_tmp


def notify_updates(unmatched_projects, send_to):
    """ Sends an email to 'send_to' with the updates performed to the jenkins jobs

    :param unmatched_projects: dictionary containing the jenkins projects to be updated
    :param send_to: email address or distribution list
    :return:
    """
    unmatched_message_list = generate_unmatched_text(unmatched_projects)
    if not unmatched_message_list:
        print("No unmatched projects found")
        return

    # Send Notification
    util.header2('Report unmatched revision')
    build_user = util.email_defaults['build_user']
    build_user_email = util.email_defaults['build_user_email']
    subject = "WARNING: solved unmatched projects found in CI definition"

    confluence_url = 'https://{}/display/TP/Continuous+Integration+Check'.format(CONFLUENCE_HOST)
    report_path = "ci_report.txt"

    with open(report_path, 'w') as report:
        report.write('Unmatched CI projects!!!\n\n')
        for line in unmatched_message_list:
            report.write(line + '\n')
        report.write('\n\nGo to the main definition of jobs to fix this')
        report.write('\n\t\t' + confluence_url)

    notification = ReportNotification(build_user, build_user_email, send_to, report_path, subject)

    print(notification)
    print('\n'.join(unmatched_message_list))
    notification.send()


def get_remote_live_branches(remote_branches, enabled_releases):
    """

    :return:
    """
    remote_live_branches = list(filter(filter_live_refs, remote_branches))
    # Sort based on a custom list, where:
    # x[0] = directory
    # x[1] = project
    # x[2] = branch   (e.g: origin/otp-1.y)
    remote_live_branches = sorted(remote_live_branches, key=lambda x: get_branch_priority_map().get(x[2].split('/')[-1], DEFAULT_BRANCH_PRIORITY))

    # Remove branches not declared as CI
    remote_live_branches = [r for r in remote_live_branches if r[2].split('/')[-1] in enabled_releases]

    return remote_live_branches


def update_manifest_dictionary(manifest_dic, manifest_file, project, branch, sub_manifests):
    """Fill the project entry points for a branch and drop it in manifest_dic

    :param manifest_dic:    output variable
    :param manifest_file:   XML element which represents the manifest
    :param project:
    :param branch:          Development line: *.y
    :param sub_manifests:   Sub-components expected in the release line [HAL|Middleware]
    :return:
    """
    with Manifest(manifest_file, project, branch) as manifest_obj:
        # Add HAL and framework projects if the projects are included in the main manifest
        for sub_manifest in sub_manifests:
            job_config_project_name = sub_manifest.name
            sub_manifest_git_dir = sub_manifest.git_dir
            if job_config_project_name in manifest_obj.projects:
                for manifest_project in manifest_obj.projects[job_config_project_name]:
                    sub_manifest_branch = get_branch_reference(manifest_project.branch)
                    sub_manifest_file = get_manifest_file(sub_manifest_branch, sub_manifest_git_dir)
                    with Manifest(sub_manifest_file, job_config_project_name, sub_manifest_branch) as sub_manifest_obj:
                        # This could be a potential problem when multiple definitions of
                        # hal or manifest are found with multiple branches as it'd delete all
                        # matches. To discriminate we need another parameter to define a key, as it
                        # could be the path, revision or upstream or any combination.
                        sub_manifest_obj.remove_project(job_config_project_name)

                        # Since the manifest itself is added as a project it's
                        # not needed in a sub-manifest because is referenced by
                        # the main manifest, e.g: otp-mdm9x28
                        manifest_obj.add_projects(sub_manifest_obj.projects)
        # Finally record the output to the main dictionary for manifests
        manifest_dic.update({branch: manifest_obj})


def calculate_master_deviations(remote_live_branches, sub_manifests, manifest_dic,
                                master_job_projects, covered_projects, unmatched_projects):
    """

    :param remote_live_branches:
    :param sub_manifests: HAL or Middleware
    :param manifest_dic:
    :param master_job_projects:  projects held in jenkins/gerrit-plugin
    :param covered_projects:
    :param unmatched_projects:
    :return:
    """

    unmatched_projects.update({master_remove: {}})
    unmatched_projects.update({master_add: {}})

    # Iterate through alive branches
    for git_dir, project, remote_live_branch in remote_live_branches:
        util.header3(remote_live_branch)

        branch = remote_live_branch.split('/')[-1]
        manifest_file = get_manifest_file(remote_live_branch, git_dir)

        # Fill the project entry points for a branch and drop it in manifest_dic
        update_manifest_dictionary(manifest_dic, manifest_file, project, branch, sub_manifests)

        # Now that the manifest object was created we need to compare against the jenkins job definitions
        # First, we are going to compare manifests vs job to get the missing parts
        for manifest_project_key, manifest_project_list in manifest_dic[branch].projects.items():
            for manifest_project_obj in manifest_project_list:
                # branch property cannot be used as there might include an upstream
                manifest_project_branch = manifest_project_obj.revision
                # Check if the manifest project is listed in HTP-CI Jenkins job
                if manifest_project_key in master_job_projects[master_branch].projects:
                    # Project is in the list corroborate revision is there too
                    jenkins_revisions = master_job_projects[master_branch].projects[manifest_project_key].revisions
                    # If branch being evaluated is available in HTP-CI project revisions
                    if manifest_project_branch in jenkins_revisions:
                        covered_revisions = covered_projects.get(manifest_project_key, [])
                        if not (manifest_project_key in covered_projects and manifest_project_branch in covered_revisions):
                            covered_revisions.append(manifest_project_branch)
                        covered_projects.update({manifest_project_key: covered_revisions})
                    else:
                        # Project is listed in HTP-CI jenkins but new branch is not
                        # Read previous branches declared in unmatched_projects
                        # Adding new branch to the unmatched projects
                        unmatched_branches = []
                        if manifest_project_key in unmatched_projects[master_add]:
                            unmatched_branches = unmatched_projects[master_add].get(manifest_project_key)
                        unmatched_branches.append(manifest_project_branch)
                        unmatched_branches = list(set(unmatched_branches))
                        unmatched_projects[master_add].update({manifest_project_key : unmatched_branches})
                # Manifest project is NOT listed in the HTP-CI jenkins job
                # Project need to be added to unmatched projects in order to be added to HTP-CI
                else:
                    # There is no branches as there is no project jet
                    # Adding new branch to the unmatched projects
                    unmatched_branches = []
                    if manifest_project_key in unmatched_projects[master_add]:
                        unmatched_branches = unmatched_projects[master_add].get(manifest_project_key)
                    unmatched_branches.append(manifest_project_branch)
                    unmatched_branches = list(set(unmatched_branches))
                    unmatched_projects[master_add].update({manifest_project_key: unmatched_branches})

    # Now calculate what projects, revisions need to be removed from jenkins HTP-CI
    # Looking for declared in master_job_projects (HTP-CI) vs covered_projects
    for jenkins_project_key in master_job_projects[master_branch].projects.keys():
        # Check if the job entry found in HTP-CI is listed in covered_projects
        # The project is not found in covered_projects, it will be removed from HTP-CI
        if jenkins_project_key not in covered_projects:
            # unmatched project should not be pointing to branch specifig, should be master
            # No branches needed as the project will be removed
            unmatched_projects[master_remove].update({jenkins_project_key: {''}})
        # Else if the job is found, need to review that branches are in jenkins HTP-CI
        else:
            jenkins_job_project_revisions = master_job_projects[master_branch].projects[jenkins_project_key].revisions
            covered_revisions = covered_projects.get(jenkins_project_key, [])
            # Iteration over job revisions declared in HTP-CI
            jenkins_rev_remove = []
            for jenkins_revisions in jenkins_job_project_revisions:
                if jenkins_revisions not in covered_revisions:
                    jenkins_rev_remove.append(jenkins_revisions)
            if len(jenkins_rev_remove) != 0:
                unmatched_projects[master_remove].update({jenkins_project_key : jenkins_rev_remove})
        # END: for manifest_dic

    # master_job_projects need to be updated, original matrix + added projects + deleted projects
    # Not making iteration over master_job_projects instead over unmatched projects
    # for jenkins_project_key in master_job_projects[master_branch].projects.keys():
    for project_remove, revisions_to_remove  in unmatched_projects[master_remove].items():
        revisions = master_job_projects[master_branch].projects[project_remove].revisions
        for revision in revisions_to_remove:
            if revision:
                revisions.remove(revision)
        revisions = list(set(revisions))
        master_job_projects[master_branch].projects.update({project_remove: JobConfigBranches(revisions)})

    for project_add, pending_revisions in unmatched_projects[master_add].items():

        if project_add in master_job_projects[master_branch].projects:
            revisions = master_job_projects[master_branch].projects[project_add].revisions
        else:
            revisions = []

        # Add pending revisions
        revisions.extend(pending for pending in pending_revisions)

        # Remove duplicates
        revisions = list(set(revisions))
        master_job_projects[master_branch].projects.update({project_add: JobConfigBranches(revisions)})

    # The code base is basically the same. Instead of executing this two times we'll just replicate
    # the 'master' result to the other projects.
    for non_master in filter(lambda x: x != master_branch, master_job_projects.keys()):
        master_job_projects[non_master].projects = master_job_projects[master_branch].projects


def is_covered(project_key, project_branch, covered_projects):
    """ Check if a project key is already present on the covered_project map """
    return project_key in covered_projects and project_branch in covered_projects[project_key]


def calculate_deviations(remote_live_branches, sub_manifests, manifest_dic, jenkins_projects, covered, unmatched):
    """

    :param remote_live_branches:
    :param sub_manifests:
    :param manifest_dic:
    :param jenkins_projects:
    :param covered:
    :param unmatched:
    :return:
    """

    # Iterate through alive branches
    for git_dir, project, remote_live_branch in remote_live_branches:
        util.header3(remote_live_branch)

        branch = remote_live_branch.split('/')[-1]
        manifest_file = get_manifest_file(remote_live_branch, git_dir)
        update_manifest_dictionary(manifest_dic, manifest_file, project, branch, sub_manifests)
        # END: with Manifest

        # Now that the manifest object was created compare against the jenkins job definitions
        # First, we are going to compare manifests vs job to get the missing parts
        for manifest_project_key, manifest_project_list in manifest_dic[branch].projects.items():
            for manifest_project_obj in manifest_project_list:
                # branch property cannot be used as there might include an upstream
                manifest_project_branch = manifest_project_obj.revision
                # Check if the manifest project is listed in the jenkins job
                if manifest_project_key not in jenkins_projects[branch].projects:
                    # The project may not be present but covered by another line
                    if is_covered(manifest_project_key, manifest_project_branch, covered):
                        if len(manifest_project_branch) == COMMIT_HASH_LENGTH:
                            manifest_project_branch = manifest_project_branch[:COMMIT_HASH_SHORT]
                        status = '({})'.format(manifest_project_branch)  # COVERED
                        jenkins_job_project_revisions = []
                        if manifest_project_key in jenkins_projects[branch].projects:
                            jenkins_job_project_revisions = jenkins_projects[branch].projects[manifest_project_key].revisions
                        jenkins_job_project_revisions.append(status)
                        jenkins_job_project_revisions = list(set(jenkins_job_project_revisions))

                        jenkins_projects[branch].projects.update({manifest_project_key: JobConfigBranches(jenkins_job_project_revisions)})
                    else:
                        # JobConfigBranches will give you a new default instance of branch
                        status = '[MISSING]'
                        jenkins_job_project_revisions = []
                        if manifest_project_key in jenkins_projects[branch].projects:
                            jenkins_job_project_revisions = jenkins_projects[branch].projects[manifest_project_key].revisions
                        jenkins_job_project_revisions.append(status)
                        jenkins_job_project_revisions = list(set(jenkins_job_project_revisions))

                        jenkins_projects[branch].projects.update({manifest_project_key: JobConfigBranches(jenkins_job_project_revisions)})
                        unmatched[branch].update({manifest_project_key: {'manifest': manifest_project_branch, 'jenkins': status, 'release': branch, 'status': status}})
                else:
                    # Covered projects are contained inside parenthesis, remove them temporally
                    jenkins_revisions = jenkins_projects[branch].projects[manifest_project_key].revisions
                    jenkins_revisions = [re.sub(r'[()]', '', _) for _ in jenkins_revisions]

                    if manifest_project_branch in jenkins_revisions:
                        covered_revisions = covered.get(manifest_project_key, [])
                        if is_covered(manifest_project_key, manifest_project_branch, covered):
                            # The project/branch is partially referenced by another release line
                            if len(manifest_project_branch) == COMMIT_HASH_LENGTH:
                                manifest_project_branch = manifest_project_branch[:COMMIT_HASH_SHORT]
                            status = '({})'.format(manifest_project_branch)  # COVERED
                            jenkins_job_project_revisions = jenkins_projects[branch].projects[manifest_project_key].revisions
                            # Remove the already covered revision and append it as COVERED
                            if manifest_project_branch in jenkins_job_project_revisions:
                                jenkins_job_project_revisions.remove(manifest_project_branch)
                            jenkins_job_project_revisions.append(status)
                            jenkins_job_project_revisions = list(set(jenkins_job_project_revisions))

                            jenkins_projects[branch].projects.update({manifest_project_key: JobConfigBranches(jenkins_job_project_revisions)})
                            unmatched[branch].update({manifest_project_key: {'manifest': manifest_project_branch, 'jenkins': manifest_project_branch, 'release': branch, 'status': status}})
                        else:
                            covered_revisions.append(manifest_project_branch)
                        covered.update({manifest_project_key: covered_revisions})
                    elif is_covered(manifest_project_key, manifest_project_branch, covered):
                        # The pair project/branch is already referenced by another release line
                        if len(manifest_project_branch) == COMMIT_HASH_LENGTH:
                            manifest_project_branch = manifest_project_branch[:COMMIT_HASH_SHORT]
                        status = '({})'.format(manifest_project_branch)  # COVERED
                        jenkins_job_project_revisions = jenkins_projects[branch].projects[manifest_project_key].revisions
                        # Remove the already covered revision and append it as COVERED
                        if manifest_project_branch in jenkins_job_project_revisions:
                            jenkins_job_project_revisions.remove(manifest_project_branch)
                        jenkins_job_project_revisions.append(status)
                        jenkins_job_project_revisions = list(set(jenkins_job_project_revisions))

                        jenkins_projects[branch].projects.update({manifest_project_key: JobConfigBranches(jenkins_job_project_revisions)})
                    else:
                        status = '[MISSING]'
                        jenkins_job_project_revisions = []
                        if manifest_project_key in jenkins_projects[branch].projects:
                            jenkins_job_project_revisions = jenkins_projects[branch].projects[manifest_project_key].revisions
                        jenkins_job_project_revisions.append(status)
                        jenkins_job_project_revisions = list(set(jenkins_job_project_revisions))

                        jenkins_projects[branch].projects.update({manifest_project_key: JobConfigBranches(jenkins_job_project_revisions)})
                        unmatched[branch].update({manifest_project_key: {'manifest':  manifest_project_branch, 'jenkins': status, 'release': branch, 'status': status}})

        # Remove  extra definitions in the job that are not mentioned in the manifests
        for jenkins_project_key in jenkins_projects[branch].projects.keys():
            # Check if the revision is being mentioned in the manifest
            if jenkins_project_key in manifest_dic[branch].projects:
                jenkins_revisions = jenkins_projects[branch].projects[jenkins_project_key].revisions
                manifest_revisions = set(project.revision for project in manifest_dic[branch].projects[jenkins_project_key])

                # Discard revisions not present in the manifest but in the jobs
                manifest_revision_patterns = []
                for m_rev in manifest_revisions:
                    if len(m_rev) == COMMIT_HASH_LENGTH:
                        m_rev = m_rev[:COMMIT_HASH_SHORT]
                    # This matches the revision, revisions surrounded by parenthesis and [meta] data
                    manifest_revision_pattern = re.compile(r'({0}|\({0}\)|\[[^]]+\])'.format(m_rev))
                    manifest_revision_patterns.append(manifest_revision_pattern)

                matched_revisions = set()
                for manifest_revision_pattern in manifest_revision_patterns:
                    for jenkins_revision in jenkins_revisions:
                        if manifest_revision_pattern.match(jenkins_revision):
                            matched_revisions.add(jenkins_revision)

                # Something changed along the way, report it.
                if len(jenkins_revisions) != len(matched_revisions):
                    jenkins_projects[branch].projects[jenkins_project_key].revisions = matched_revisions
                    unmatched[branch].update({jenkins_project_key: {'manifest': '', 'jenkins': '', 'release': branch, 'status': ''}})
            else:
                # If the project is not defined remove it entirely,
                status = '[REMOVE]'
                unmatched[branch].update({jenkins_project_key: {'manifest': '', 'jenkins': '', 'release': branch, 'status': status}})
        # END: for manifest_dic
    # END: branch


def calculate_jobs_to_trigger(remote_live_branches, sub_manifests, manifest_dic, projects_to_trigger, \
                              gerrit_project, gerrit_branch, jenkins_job_definition):
    """

    :param remote_live_branches:
    :param sub_manifests:
    :param manifest_dic:
    :param projects_to_trigger
    :param gerrit_project:
    :param gerrit_branch:
    :param jenkins_job_definition:
    :return:
    """

    # Iterate through alive branches
    for git_dir, project, remote_live_branch in remote_live_branches:
        util.header3(remote_live_branch)

        branch = remote_live_branch.split('/')[-1]
        manifest_file = get_manifest_file(remote_live_branch, git_dir)

        update_manifest_dictionary(manifest_dic, manifest_file, project, branch, sub_manifests)
        # END: with Manifest

        # Now that we have information of the life branch's manifest,
        # Need to see if the project and branch that triggered the HTP-CI job are present
        # If so, then they are added into projects_to_trigger

        for manifest_project_key, manifest_project_list in manifest_dic[branch].projects.items():
            if gerrit_project == manifest_project_key:
                for manifest_project_obj in manifest_project_list:
                    # branch property cannot be used as there might include an upstream
                    manifest_project_branch = manifest_project_obj.revision
                    if gerrit_branch == manifest_project_branch:
                        projects_to_trigger.update({branch: jenkins_job_definition[branch].name})


def create_page(handler, page_name, parent_page):
    """ Creates a new Confluence Page based on a page name and its parent

    In case the page already exists it just queries its meta information

    The parent_page must exists in order to attach a new children

    :param handler: Confluence connection
    :param page_name: String which will serve as the title
    :param parent_page: String to anchord the page in case it does not exist
    :return: a tuple containing its page_id, version and current html contents
    """
    tries = 0
    page_id = None

    if not handler:
        handler = Query()

    results = handler.search(limit=1, title=page_name, content='page').results
    if results:
        for page in results:
            page_id = page.id
    else:
        print("Page '{}' cannot be found, trying to create a new resource".format(page_name))

        # Validate that the parent page exists, otherwise rely on the default one.
        parent_id = resolve_parent_page(handler, parent_page)

        try:
            # Create empty page
            handler.create_child_page(page_name, parent_id, value="New page")

            # Recalculate the id in case the resource is freshly created
            while tries < MAX_RETRIES and not page_id:
                for page in handler.search(limit=1, title=page_name, content='page').results:
                    page_id = page.id

                tries = tries + 1
                time.sleep(SLEEP_TIME_SECONDS)

        except ConfluenceAlreadyExistException as already_exist:
            print(already_exist)

            # If we reached this stage probably Confluence has failed again, the page exists but the
            # searches return nothing. We'll try it one more time by checking its supposed parent to
            # see if it's listed as a children.
            children_list = handler.get_children(parent_id, expand='page')
            for child in children_list.page.results:
                if child.type == 'page' and child.title == page_name:
                    page_id = child.id

        except BaseException:
            raise BaseException('Unable to create: {} -> {}'.format(parent_page, page_name))

    # If by this point page_id is not set, something is wrong
    if not page_id:
        raise ConfluencePageNotFound('Unable to get page_id for {}'.format(page_name))

    query_version = handler.read_content(page_id=page_id, expand='version.number')
    query_storage = handler.read_content(page_id=page_id, expand='body.storage')

    if query_version and query_storage:
        version_number = query_version.version.number
        confluence_content = query_storage.body.storage.value

    return page_id, version_number, confluence_content


def resolve_parent_page(handler, title):
    """ Resolves the parent page, if not available create one from the root parent.

    :param handler: Confluence connection
    :param page_name: Full name of the page
    @return:
    """
    parent_id = None
    default_parent_title = 'Auto-Generated'

    if not handler:
        handler = Query()

    for page in handler.search(limit=1, title=title, content='page').results:
        parent_id = page.id

    # If parent_id has not been resolved by this moment, generate a default one.
    if not parent_id:
        util.debug("Parent page '{}' does not exist, relying on default".format(title))
        parent_id, *_ = create_page(handler, title, default_parent_title)

    return parent_id


def is_new_content(confluence_content, html_content):
    """ Checks if the contents between the remote and local source are equal

    It removes the dynamic 'macro-id' to calculate this.

    :param confluence_content: old content
    :param html_content: new content to be uploaded
    :return: weather or not they have the same content
    """
    confluence_content = re.sub(r'ac:macro-id="[^"]+"', '', confluence_content)
    filtered_html_content = re.sub(r'ac:macro-id="[^"]+"', '', html_content)

    return confluence_content != filtered_html_content


def get_branch_reference(reference):
    """ Based on a reference check if its a fixed hash or a live reference

    :param reference: reference in the form of hash or named reference
    """
    return reference if COMMIT_HASH_PATTERN.match(reference) else 'origin/' + reference


def create_attachment_binary(handler, page_id, attachment_name=None):
    """ Submits a dummy attachment to the page referenced by the page_id

    @param handler: Confluence connection
    @param page_id: Numeric value representing an unique page identifier
    @param attachment_name: Image to be submitted
    :return: Attachment Object
    """

    if not handler:
        handler = Query()

    if not attachment_name:
        return

    attachment_query = handler.get_attachment_url(page_id=page_id)
    if not attachment_query.results:
        util.warning('No attachments are available, lets create the first version')
        attachment_content_new_binary = open(attachment_name, "rb").read()
        initial_form = {
            'file': (attachment_name, attachment_content_new_binary, 'multipart/form-data'),
            'comment': 'Initial version',
            'minorEdit': "true",
        }
        response = handler.create_attachment(page_id=page_id, multipart_form_data=initial_form)
        print(response.text)
        # Recalculate the id
        attachment_query = handler.get_attachment_url(page_id=page_id)

    return attachment_query


def upload_attachment_binary(handler, page_id, attachment_id, attachment_name):
    """ Uploads a serializable objects into a json file to a Confluence page

    :param handler: Confluence connection
    :param page_id: Numeric value representing an unique page identifier
    :param attachment_id: Numeric value representing an unique attachment
    :param attachment_name: Pathname to the image to be uploaded as part of the contents
    :return: None
    """
    if not handler:
        handler = Query()

    last_updated = datetime.today().strftime("%c")
    attachment_content_new_binary = open(attachment_name, "rb").read()
    form_data = {
        'file': (attachment_name, attachment_content_new_binary, 'multipart/form-data'),
        'comment': last_updated,
        'minorEdit': "true",
    }
    response = handler.update_attachment(page_id, attachment_id, form_data)
    print(response.text)

def get_page_id(title):
    """
    :param title: string
    :return:
    """

    query = Query()
    page_id = None
    try:
        for page in query.search(limit=1, title=title, content='page').results:
            page_id = page.id
            break
        if not page:
            print("WARNING: {} not found!".format(title))
    except:
        print("Warning, exception when trying to find {}".format(title))

    return page_id

def get_page_title(page_id):
    """
    Get the Confluence page title by it's page id

    :param page_id: string
    :return:        string
    """

    query = Query()
    page_title = None
    try:
        page_title = query.read_content(page_id=page_id).title
    except:
        print("Warning, exception when trying to find page with id = {}".format(page_id))

    return page_title
