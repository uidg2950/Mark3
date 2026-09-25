#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2016-2023 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     cmlib/gerrit/util.py
# *
# * Description:
# *
# *****************************************************************************
"""
import json
import re
import urllib
import datetime
import os
from http.client import NOT_FOUND

from cmlib.gerrit.access import ProjectAccessInfo
from cmlib.gerrit.accounts import AccountInfo, AccountDetailInfo
from cmlib.gerrit.author import GitPersonInfo
from cmlib.gerrit.branch import BranchInfo
from cmlib.gerrit.change import RelatedChangeAndCommitInfo, RelatedChangesInfo
from cmlib.gerrit.commit import CommitInfo
from cmlib.gerrit.dependency import Dependency
from cmlib.gerrit.groups import GroupInfo
from cmlib.gerrit.project import ProjectInfo
from cmlib.gerrit.review import ChangeInfo, ReviewResult, ReviewerResult
from cmlib.gerrit.revision import Revision
from cmlib.repo.util import get_ticket_list
from cmlib.repo.util import DEPENDS_PATTERN_STR, BUILD_OPTIONS_PATTERN, TICKET_PATTERN
from cmlib.util import sanitize, BUIDIR_WIN, buidir
from cmlib.util import util
from cmlib.util.util import separator, warning, execute_cmd

# Word size
PAGE_SIZES = ['2K', '4K']

# e.g.: 2018-06-06 23:50:32.713000000
GERRIT_TIMESTAMP_FORMAT = '%Y-%m-%d %H:%M:%S.%f000'

COPYRIGHT_ACCEPTED_PATTERN = re.compile('''
                                        (               # Start group 0
                                         \(c\)          # Matches (c)
                                         | copyright
                                         | ©            # Matches U+00A9
                                        )   # End group 0
                                        ''',
                                        re.VERBOSE + re.UNICODE + re.IGNORECASE)

# Since .service files do not allow comments we have to discard them
COPYRIGHT_EXCLUDED_FILE_PATTERN = re.compile(r"""
      .*UT\.xml$    # Ignore ATP generated files
    | .*\.arxml$    # autosar config files
    | .*\.cer$      # ignore cer files
    | .*\.pem$      # ignore pem files
    | .*\.json$     # json does not allow comments
    | .*\.key$      # certificate file
    | .*\.pub$      # Public key
    | .*\.opt$      # opt files used for compiler options
    | .*\.service$  # Ignore empty services files
    | .*\.COF$      # World Magnetic Model co-efficients file
    | .*\.cfg$      # Vectorcast
    | .*\.env$      # Vectorcast
    | .*\.mfg$      # Vectorcast
    | .*\.tst$      # Vectorcast
    | .*/ATP/.*   # .*/ATP/.*
    | .*ATP_suite.* # ATP_suite
    | .*Vehicle_Micro/Test/.*\.xml # TVIP suites
    | .*Doxyfile$   # Skip Auto-generated Doxyfile files
    | .*group$      # Ignore group file
    | .*passwd$     # Ignore passwd file
    | .*cov.ignore$ # Ignore coverage ignore file
    | .*shadow$     # Ignore shadow file
    | .*securetty$  # TP-33545
    | .*sd31\.txt$  # wifi: bdata-cu.SD31.txt [131893]
    | ^\.\w+$                   # Match hidden files
    | ^(\w+/)*\w+/\.[\w\W]+$    # Match hidden files
    | .*\.gitignore$        # Skip gitignore file
    | ^\w*(?<!conti)/.+\.mk$    # Non-conti specs file
    | .*TP_TVIP_SW_FUNC_HEADER_TEMPLATE$ # tvip autogen
    | .*Vehicle_Tools$ # Ignore Vehicle_Tools submodule tvip
    | .*TVIP/tvip_microsar.* #Skip Microsar modules
    | btmgr/.*                                  # p1/package/conti/conti-wifi
    | fsskel/etc/dbus-1/system.d/dnsmasq.conf   # TP-20339
    | fsskel/etc/machine-id                     # FERMI bring-up
    | fsskel/etc/modules-load.d/.*              # TP-48490
    | fsskel/etc/usb/boot_hsusb_comp            # FERMI bring-up
    | fsskel/sbin/usb/compositions/empty                # FERMI bring-up
    | fsskel/sbin/usb/compositions/(hsic|hsusb)_next    # FERMI bring-up
    | target/(extap|modemap)/tst/etc/ssh_.*     # FERMI bring-up
    | release-host/.*                          # Tools for ut
    | .*/sample[^/]*\.mtd                      # ut resource
    | .*/[^/]*\.mbn                            # binary files
    | unit-tests/.*\.mp3                       # audio for unit tests
    | unit-tests/.*/wav\d+$                   # empty file
    | .*[.]pfm$                                 # QWES certificate
    | .*[.](inc|bb(append|class)?)$            # Bitbake
    | .*/files/.*[.]patch                      # Bitbake
""", re.VERBOSE + re.IGNORECASE)


def filter_changes(change):
    """Remove non useful changes as Abandoned and Merged ones

    :param change:
    :return:
    """
    return_value = None
    if change.status in ['ABANDONED', 'MERGED']:
        util.warning('{} is {}!!'.format(change.number, change.status))
    else:
        return_value = change

    return return_value

def printDict(_dict, level=0, indent=3):
    """ print a nested dictionary recursively with indent
    :param _dict:   dictionary (level) to print
    :param level:   indent level
    :param indent:  amount of space chars to indent
    """
    for key, value in _dict.items():
        if isinstance(value, dict):
            print(" " * (indent * level) + "{}:".format(key))
            printDict(value, (level+1))
        else:
            print(" " * (indent * level) + "{}: {}".format(key, value))



def copyright_file_filter(file):
    """Based on this criteria we can set a filer to exclude certain patterns

    :param file: Tuple in for format of (filename, stats)
    :return:
    """
    return_value = None

    filename, stats = file
    if filename == util.COMMIT_MSG_PATH:
        print('Skip copyright verification for COMMIT_MSG: {}'.format(filename))
    elif COPYRIGHT_EXCLUDED_FILE_PATTERN.match(filename):
        print('Skip copyright verification: {}'.format(filename))
    elif 'status' in stats and stats['status'] == 'D':
        print('Skip copyright verification for deleted: {}'.format(filename))
    elif 'binary' in stats and stats['binary']:
        print('Skip copyright verification for binary: {}'.format(filename))
    else:
        return_value = filename

    return return_value


def from_json(json_object):
    """

    @param json_object:
    @return:
    """
    if 'registered_on' in json_object:
        json_object = AccountDetailInfo(json_object)
    elif '_account_id' in json_object and 'name' in json_object and 'username' in json_object:
        json_object = AccountInfo(json_object)
    elif 'group_id' in json_object and 'owner_id' in json_object:
        json_object = GroupInfo(json_object)
    elif 'id' in json_object and 'state' in json_object:
        json_object = ProjectInfo(json_object)
    elif 'id' in json_object:
        if 'project' in json_object and 'branch' in json_object and 'change_id' in json_object:
            json_object = ChangeInfo(json_object)
    elif 'message' in json_object and 'parents' in json_object:
        json_object = Revision(json_object)
    elif 'ref' in json_object and 'revision' in json_object:
        json_object = BranchInfo(json_object)
    elif 'inherits_from' in json_object and 'local' in json_object:
        json_object = ProjectAccessInfo(json_object)
    elif "change_id" in json_object and "commit" in json_object and \
        "_change_number" in json_object and "_revision_number" in json_object and \
        "_current_revision_number" in json_object and "status" in json_object:
        json_object = RelatedChangeAndCommitInfo(json_object)
    elif "commit" in json_object and "parents" in json_object and \
        "author" in json_object and "subject" in json_object:
        json_object = CommitInfo(json_object)
    elif "name" in json_object and "email" in json_object and \
        "date" in json_object and "tz" in json_object:
        json_object = GitPersonInfo(json_object)
    elif "changes" in json_object and len(json_object) == 1:
        json_object = RelatedChangesInfo(json_object)
    elif 'input' in json_object:
        json_object = ReviewerResult(json_object)
    elif 'labels' in json_object or 'reviewers' in json_object or 'ready' in json_object:
        json_object = ReviewResult(json_object)

    return json_object


def parse_change_id(change_id, package=None, branch=None):
    '''Returns Identifier that uniquely identifies one change.

    This can be:
        an ID of the change in the format "'<project>~<branch>~<Change-Id>'"
        a Change-Id if it uniquely identifies one change
        a legacy numeric change ID

    :param change_id:
    :param package:
    :param branch:
    :return:
    '''
    change_id_list = []

    if package and branch:
        change_id_list.append(urllib.parse.quote_plus(package))
        change_id_list.append(urllib.parse.quote_plus(branch))

    change_id_list.append(urllib.parse.quote_plus(change_id))

    parsed_change_id = '~'.join(change_id_list)

    return parsed_change_id


def parsed_file_id(file_id):
    '''

    :param file_id:
    :return:
    '''
    return urllib.parse.quote_plus(file_id)


def tokenize_dependency(dependency_str):
    """Convert from string 'Change id: token, token' to a list

    :param dependency_str:
    :return:
    """
    token_dependencies = []
    dependency_id = dependency_str.split(':')[-1]
    dependency_row_list = sanitize.sanitize_dependency(dependency_id)
    if len(dependency_row_list) == 1:
        token_dependencies.append(dependency_row_list[-1])
    else:
        token_dependencies.extend(dependency_row_list)

    return token_dependencies


def calculate_dependency(handler, dependency_id, depends_pattern, collector=[]):
    """

    @param handler: gerrit connection
    @param dependency_id: str in the form of digits or 'Change-Id' format
    @param depends_pattern: Regular expression to catch recursive dependencies
    @param collector: This shared variable is used when recursion is activated to keep track of all
                      the changes-id
    :return:
    """
    gerrit_command = handler
    token_dependencies = tokenize_dependency(dependency_id)

    # With the list in place get the full dependencies among them
    second_level = []
    for dependency in token_dependencies:
        if dependency not in collector:

            util.header2('Dependency found!')
            dep_related_changes = gerrit_command.query_changes(change_id=dependency, flags=['ALL_REVISIONS'])

            if not dep_related_changes:
                util.warning('No changes related to {}'.format(dependency))
                continue

            # Careful with this this could lead to unwanted branches
            revisions = list(filter(filter_changes, dep_related_changes))
            if not revisions:
                continue

            # Only add the dependency if it's in the right state
            collector.append(dependency)

            if len(revisions) > 1:
                print("WANING: Duplicated entries for '{}'".format(dependency))

            # Get the last updated revision
            revisions = sorted(revisions, key=lambda c: datetime.datetime.strptime(c.updated, GERRIT_TIMESTAMP_FORMAT))
            latest_revision = revisions.pop()

            related_id = latest_revision.id
            related_number = latest_revision.number
            revision_change_id = latest_revision.change_id
            related_revision = latest_revision.current_revision
            revision_number = latest_revision.revisions[related_revision].number

            # These values are needed in case multiples review are associated to
            # a single change-id
            revision_package = latest_revision.project
            revision_branch = latest_revision.branch

            dep_current_revision = gerrit_command.get_commit(revision_change_id, revision_package, revision_branch)
            dep_review_commit_msg = dep_current_revision.message

            print('\n--{} {}/{}'.format(related_id, related_number, revision_number))

            # Get all the matches
            listed_dependencies = []
            for line in dep_review_commit_msg.splitlines():
                if depends_pattern.match(line):
                    listed_dependencies.extend(tokenize_dependency(line))

            # Remove references already covered
            listed_dependencies = [c for c in listed_dependencies if c not in collector]

            # Query against remaining dependencies
            for change_id in listed_dependencies:
                second_dependencies = calculate_dependency(gerrit_command, change_id, depends_pattern, collector)
                second_level.extend(second_dependencies)
        else:
            print('Circular dependency found, skipping {}'.format(dependency))

    token_dependencies += second_level

    return token_dependencies


def calculate_flags(commit_msg_line):
    """

    :param commit_msg_line:
    :return:
    """
    return_value = set()

    # Remove the flags patten
    commit_msg_line = BUILD_OPTIONS_PATTERN.split(commit_msg_line)[-1]
    for flag in separator.split(commit_msg_line):
        if flag:
            return_value.add(flag)

    return return_value


def convert_to_changeid(handler, tokenize_dependency):
    """ Based on a List of dependencies get their long values in the gerrit server

    @param handler: Instance of GerritCommand
    @param tokenize_dependency: List of dependencies

    @return: A normalized dependency list in the long format Change-In: Ihash
    """

    # Convert id's to change-id
    if any([_ for _ in tokenize_dependency if re.match(r'\d+', _)]):
        util.header3('Translate reviews')
        normalized_dependencies = []
        for dependency in tokenize_dependency:
            if re.match(r'\d+', dependency):
                revisions = handler.query_changes(change_id=dependency, flags=['ALL_REVISIONS'])
                if revisions:
                    latest_revision = revisions.pop()
                    print('{} -> {}'.format(dependency, latest_revision.change_id))
                    dependency = latest_revision.change_id
                else:
                    util.warning('dependency {} cannot be found'.format(dependency))
            else:
                pass  # Old and boring Change-Id format
            normalized_dependencies.append(dependency)
        tokenize_dependency = normalized_dependencies
    return tokenize_dependency


def convert_dependency_list(handler, dependency_list):
    """Transform dependencies from a list of change-id to a list of Review objects with project and id

    :param handler: Gerrit connector
    :param dependency_list:
    :return:
    """
    dependency_refs_list = []

    for dependency in dependency_list:
        dependency_changes = handler.query_changes(change_id=dependency, flags=['ALL_REVISIONS'])

        # Check if Change-ID returned something
        if not dependency_changes:
            util.warning('No changes related to {}'.format(dependency))
            continue

        # If not direct match use the last one, 'hopefully' the newest one.
        # Integrator of the future please implement the __gt__ method in the
        # Change object implementation

        # FIXME: find a way to get related projects and associate them to a manifest?
        # If we fetch the latest then we do cannot assure
        dependency_review = list(filter(filter_changes, dependency_changes))
        if not dependency_review:
            continue

        if len(dependency_review) > 1:
            print("WANING: Duplicated entries for '{}'".format(dependency))

        # Get the most recent one
        dependency_review = sorted(dependency_review, key=lambda c: datetime.datetime.strptime(c.updated, GERRIT_TIMESTAMP_FORMAT))
        dependency_review = dependency_review[-1]

        #  e.g: p1/package/conti/conti-ipc
        dep_project = dependency_review.project
        dep_change_id = dependency_review.change_id
        dep_branch = dependency_review.branch
        dependency_current_revision = dependency_review.current_revision

        # e.g: 'refs/changes/37/11337/4
        # reference used by repo download format '11337/4
        dep_refspec = dependency_review.revisions[dependency_current_revision].ref
        dep_refspec = '/'.join(dep_refspec.split('/')[-2:])

        # Query for the number of parents to know if it's a merge review
        current_revision = handler.get_commit(dep_change_id, dep_project, dep_branch, dependency_current_revision)

        # Check if the commit has dependency with other packages
        related_changes = handler.get_related_changes(dep_change_id, dep_project, dep_branch)

        # At this moment two scenarios causes the behavior to change.
        if current_revision.is_merge_commit:
            dep_download = 'checkout'
        elif related_changes.changes:
            dep_download = 'checkout'
        else:
            dep_download = 'cherry-pick'

        dependency_obj = Dependency(dep_project, dep_branch, dep_refspec, dep_download)
        if dependency_obj not in dependency_refs_list:
            print(dependency_obj)
            dependency_refs_list.append(dependency_obj)

    return dependency_refs_list


def convert_dependency_list_str(dependency_refs_list):
    """Converts a list Dependency objects into the processed structure used to apply dependencies

    :param dependency_refs_list: list of Dependency objects containing change-id
    :return:
    """
    dependency_refs_format = '{project}:{ref}:{download}:{branch}'
    dependency_refs_list = [vars(dep) for dep in dependency_refs_list]
    dependency_refs_list = [dependency_refs_format.format(**p) for p in dependency_refs_list]
    dependencies_refs_str = ','.join(dependency_refs_list)

    return dependencies_refs_str


def check_for_rebase(gerrit_command, review_package, review_branch, current_revision):
    """Verify the revision under inspection is on top of the latest commit integrated
    in the remote.

    :param gerrit_command: command handler
    :param review_package: package under inspection
    :param review_branch: branch under inspection
    :param current_revision: commit id under inspection
    :return: list with bool and parents
    """
    remote_branch_info = gerrit_command.get_branch(review_package, review_branch)
    parents = current_revision.parents  # Calculate parents branch and compare top commit
    is_on_top = False
    parent_branches = []
    for parent in parents:
        parent_commit = parent.commit
        parent_subject = parent.subject

        util.header2('Check parent information')
        parent_reviews = gerrit_command.query_changes(commit_id=parent_commit)
        for parent_review in parent_reviews:
            # Look for all related changes based on the Change-Id value
            parent_review_changes = gerrit_command.query_changes(parent_review.change_id)
            for parent_review_change in parent_review_changes:
                try:
                    parent_branches.append(parent_review_change.branch)
                except AttributeError:
                    util.warning('Not parent information for {}'.format(parent_subject))

        # Verify if parent is the latest change in the branch
        is_on_top = parent_commit == remote_branch_info.revision

    return [is_on_top, parent_branches]


def get_ticket_list_from_commit_msg(commit_msg_dic):
    """Return all matching tickets in the commit message

    :param commit_msg_dic:  The whole commit message as a dictionary
    :return: list of tickets as strings
    """
    ticket_list = []
    commit_msg_str = commit_msg_dic.get('content')

    if TICKET_PATTERN.match(commit_msg_str):
        ticket_list.extend(get_ticket_list(commit_msg_str))

    # Remove duplicates
    ticket_list = list(set(ticket_list))

    return ticket_list


def generate_depends_pattern(release_id: str = None):
    """ If a release_id is provided add it as an optional match """

    depends_pattern_str = DEPENDS_PATTERN_STR
    depends_pattern_str += r'(?:_{})?:'.format(release_id) if release_id else ':'

    # Generate the RE object
    depends_pattern = re.compile(depends_pattern_str, re.IGNORECASE)

    return depends_pattern


def get_dependency_list_from_commit_msg(handler, change_id: str, commit_msg: dict, release_id=None):
    """Retrieve gerrit dependencies based on the ChangeId declared by using Depends-On:
    in the commit message

    @param handler: Handler for gerrit connections
    @param change_id: ID used by gerrit to categorize changes
    @param commit_msg: The whole commit message
    @param release_id: Filter value
    :return: list
    """
    dependency_list = []
    commit_msg_lines = commit_msg.get('content').splitlines()

    # When a release id is provided it appends an optional pattern
    depends_pattern = generate_depends_pattern(release_id)

    for line in commit_msg_lines:
        if depends_pattern.match(line):
            dependency_list.extend(
                calculate_dependency(handler, line, depends_pattern, dependency_list[:]))

    dependency_list = list(set(dependency_list))    # Remove duplicates and change itself if part of dependencies
    if change_id in dependency_list:                # Remove itself if present
        dependency_list.remove(change_id)

    return dependency_list


def get_flags_list_from_commit_msg(commit_msg: dict):
    """ Returns a list based on the Flags: pattern

    :param commit_msg: dictionary of the whole commit message as a string
    :return:
    """
    flags_list = []
    commit_msg_lines = commit_msg.get('content').splitlines()

    for line in map(str.strip, commit_msg_lines):
        if BUILD_OPTIONS_PATTERN.match(line):
            flags_list.extend(calculate_flags(line))

    # Strip white lines
    flags_list = [_.strip() for _ in flags_list]

    return flags_list


def remove_tags_references(project_access_info):
    """ Remove references to refs/tags/ as no changes can be submitted against them
    @param project_access_info: dictionary based on ProjectAccessInfo
    @return:
    """
    tag_ref_pattern = re.compile('refs/tags/')
    return {ref: v for ref, v in project_access_info.items() if not tag_ref_pattern.match(ref)}

def filter_dict(dictionary, residual_filter):
    """ Remove keys which do not contain owner_residual_filter
    @param dictionary: dictionary to check
    @param residual_filter: string for which results are preserved if contained...
    @return: dict: reduced dictionary
    """
    return {ref: v for ref, v in dictionary.items() if residual_filter in ref}

def get_owners(handler, package, exclude_uuid, translate_uuid=True, owner_residual_filter=None):
    """

    :param handler: GerritCommand instance
    :param package:
    :param exclude_uuid:
    :param owner_residual_filter: filter owner list according to given string
    :return:
    """
    return_value = []
    project_access_info = handler.get_access_rights(package)

    package_uuids = []

    # Sanitize entries to avoid wasting calls to the server
    filtered_project_access_info = remove_tags_references(project_access_info.local)

    if owner_residual_filter != None:
        print("get_owners: Remove entries not containing: '{}'".format(owner_residual_filter))
        filtered_project_access_info = filter_dict(filtered_project_access_info, owner_residual_filter)
        print("Owners after using residual filter:")
        printDict(filtered_project_access_info)

    for reference, access_section_info in filtered_project_access_info.items():
        try:
            if access_section_info.owner:
                package_uuids.extend(access_section_info.owner.UUIDs)
            else:
                print("INFO: No owner defined for {}".format(reference))
        except AttributeError:
            print('ERROR: unable to calculate owners of {}:{}'.format(package, reference))

    # Remove hard-coded values
    package_uuids = list(filter(exclude_uuid, package_uuids))

    if translate_uuid:
        for uuid in package_uuids:
            try:
                return_value.extend(handler.get_group_members(uuid))
            except urllib.error.HTTPError as error:
                if error.code == NOT_FOUND:
                    warning('Unable to find owner, check for access rights')
                else:
                    print('ERROR: not able to calculate owners:', error)
    else:
        return_value = package_uuids

    # Remove duplicates generated by get_group_members
    return set(return_value)


def get_urls(release_id, job_name, baseline_name, review_number, revision_number):
    """ Miscellaneous all-mighty function to get several stuff

    :param release_id:
    :param job_name:
    :param baseline_name:
    :param review_number:
    :param revision_number:
    :return:
    """

    # Calculate drives for logs and binaries
    machine = 'DSU' if "tvip" not in release_id else 'ZUD6265G'

    # Publish urls are http
    publish_base_url = '/'.join([util.publish_url, 'builds', machine, job_name])
    publish_base_url = '/'.join([publish_base_url, str(review_number), str(revision_number)])

    # shared drives are NFS paths
    shared_base_url = '\\'.join([BUIDIR_WIN, machine, job_name])
    shared_base_url = '\\'.join([shared_base_url, str(review_number), str(revision_number)])

    # While local paths can be either NFS or linux
    local_base_url = os.path.sep.join([buidir, machine, job_name])
    local_base_url = os.path.sep.join([local_base_url, str(review_number), str(revision_number)])

    # NFS paths
    build_images_path = []

    if "tvip" not in release_id:
        flavor = 'host' if 'host' in release_id else 'target'   # otp-host does not point to target

        # Target logs
        target_log_url = '/'.join([publish_base_url, 'logs', flavor])

        # Binaries staging
        for page_size in PAGE_SIZES:
            page_size_path = '\\'.join([shared_base_url, 'release', 'images', 'devel', page_size])
            local_size_path = os.path.sep.join([local_base_url, 'release', \
                                  'images', 'devel', page_size])

            if os.path.exists(local_size_path):
                build_images_path.append(page_size_path)
            else:
                print("Images for {} ar not available at: {}".format(page_size, page_size_path))
    else:
        # Tvip drops its logs in the same level as binaries
        target_log_url = publish_base_url
        build_images_path.append('\\'.join([shared_base_url, baseline_name]))

    # Klocwork report
    directory_name = job_name if 'tvip' in release_id else baseline_name
    kw_report_url = '/'.join([util.publish_url, 'documents', release_id, directory_name,\
        str(review_number), str(revision_number), 'kw_report.txt'])

    # Google Test coverage reports, change 'host' to 'target' when UT in target gets enabled
    gt_report_url = '/'.join([publish_base_url, 'unit_test_reports.tar.gz'])

    return [target_log_url, build_images_path, kw_report_url, gt_report_url]


def is_valid_commit_msg(commit_msg):
    """ Ensures the basic requirements are followed for the commit message

    @type commit_msg: dict
    """
    if not commit_msg:
        return False

    is_valid = True
    content = commit_msg.get('content')
    if content:
        lines = content.splitlines()
        # The second line should be empty
        if len(lines) > 1:
            is_valid = not lines[1]
    else:
        is_valid = False

    return is_valid


def dependency_overlap(review: ChangeInfo, dependencies: list):
    """ Verifies that no dependencies overlap

    @param review: gerrit Review
    @param dependencies: gerrit Dependency
    @return: Either there's an overlap or not
    """
    # We can safely join the reviews as we look for collisions only
    review_list = [review] + list(dependencies)
    pair_list = [(review.branch, review.project) for review in review_list]

    return len(pair_list) != len(set(pair_list))


def send_ssh(command, change_id, flags=None):
    """ This is a legacy method to access the gerrit information

    In the future all references to this 'ssh' method should be changed to the _send_get method which can be used in
    both linux and windows environments.

    @param command:
    @param change_id:
    @param flags:
    """
    # host = self.gerrit_host.split('.')[0]
    host = 'buic-scm'  # We still don't have ssh access to the new host
    flags = ' '.join(flags) if isinstance(flags, list) else flags

    query_cmd = r'ssh {host} gerrit {command} {flags} "{change}"'
    query_cmd = query_cmd.format(host=host, command=command, flags=flags, change=change_id)

    # Two rows are retrieved from the command, we need the first one
    # which contains the query_review response. The second one contains
    # information regarding the execution metrics
    query_info = execute_cmd(query_cmd, verbose=True)
    query_info_lines = query_info.splitlines()

    # Last element of the list contains performance information like:
    # {"type":"stats","rowCount":2,"runTimeMilliseconds":33...
    # so we can discard the last element
    query_info_lines.pop()

    if query_info_lines:
        return json.loads(query_info_lines[-1], object_hook=from_json)


def query_review(change_id):
    """Queries for changes using the gerrit command inside the server

    :param change_id:
    :return:
    """
    command = 'query'
    flags = ['--format=JSON', '--current-patch-set', '--files']
    return send_ssh(command, change_id, flags=flags)
