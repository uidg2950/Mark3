#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2016-2025 Continental Automotive Systems, Inc., all rights reserved
# *  Copyright 2025 AUMOVIO. All rights reserved.
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:
# *
# *
# * Description:
# *
# *****************************************************************************
"""
import io
import os
import re
import xml.etree.ElementTree as ET
from subprocess import CalledProcessError

from cmlib.gerrit.change import RelatedChangesInfo
from cmlib.gerrit.revision import Revision
from cmlib.util.util import execute_cmd
from cmlib.jira.util import TICKET_FORMAT_PATTERN

MANIFEST_FILE_NAME = 'default.xml'
HAL_MANIFEST_FILE_NAME = 'default-hal.xml'
FRAMEWORK_MANIFEST_FILE_NAME = 'default-framework.xml'
MANIFEST_REMOTE_REPO = 'buic-scm:p1/project/otp/manifest'
FILTER_BRANCH_PATTERN = re.compile("""(
                                     HEAD                   # HEAD duplicates master
                                   | -evb-                  # old EVB manifests
                                   | otp-fs-1.y             # not longer in use
                                   | otp-rb-1.y             # not longer in use
                                   | otp-pc-1.y             # not longer in use
                                   | otp-pc-2.y             # not longer in use
                                   | otp-1.5.2.y            # Not being built
                                   | otp-1.7.y              # Not being built
                                   | otp-2.y                # Not supported
                                   | .*le201.*              # Merged into mainline
                                   | .*stable.*             # FIXME: remove when stable becomes a thing.
                                   | .*daily.*              # FIXME: remove when stable becomes a thing.
                                   | otp-mdm9x40-2.y        # Not used
                                   | sandbox                # Filter all sandbox
                                   | otp-.*-dev-.*          # Dev branches
                                   | master                 # Do not track master branches
                                   | otp.*-nadif-.*         # nadif branches not longer in use
                                   | otp.*-julius-.*         # nadif branches not longer in use
                                   | otp-.*-openssl-.*      # bye bye openssl
                                   | otp.*-mdm9x50-le23-.*  # 9650 LE got merged to mainline
                                   | otp.*-swl-feature-.*  # 9650 LE got merged to mainline
                                   | otp.*-sdx24-.*         # Anything related to SDX24
                                   | .*-(mdm9x28-aivc|framework)-r00004.1-.*  # No more CPL Qualcomm reporting
                                   | .*-(mdm9x28|framework)-r00095.1-.*  # Integrated into mainline, be careful with repeated release lines on different HW
                                   | .*-(mdm9x28|framework)-r00100.1-.*  # Integrated into mainline, be careful with repeated release lines on different HW
                                   | .*-(mdm9x28|framework)-r00105.1-.*  # Integrated into mainline, be careful with repeated release lines on different HW
                                   | .*-(mdm9x28|framework)-r00110.1-.*  # Integrated into mainline, be careful with repeated release lines on different HW
                                   | .*-(mdm9x28|framework)-r00115.1-.*  # Integrated into mainline, be careful with repeated release lines on different HW
                                   | .*-(mdm9x28|framework)-r00126.1-.*  # Integrated into mainline, be careful with repeated release lines on different HW
                                   | .*-(mdm9x28|framework)-r00130.1-.*  # Integrated into mainline, be careful with repeated release lines on different HW
                                   | .*-(mdm9x28|framework)-r00137.1-.*  # Integrated into mainline, be careful with repeated release lines on different HW
                                   | .*-(mdm9x28|framework)-r00143.1-.*  # Integrated into mainline, be careful with repeated release lines on different HW
                                   | .*-(mdm9x28|framework)-r00146.1-.*  # Integrated into mainline, be careful with repeated release lines on different HW
                                   | .*-(mdm9x28|framework)-r00147.1-.*  # Integrated into mainline, be careful with repeated release lines on different HW
                                   | .*-(mdm9x28|framework)-r00150.1-.*  # Integrated into mainline, be careful with repeated release lines on different HW
                                   | .*-(mdm9x28|framework)-r00151.1-.*  # Integrated into mainline, be careful with repeated release lines on different HW
                                   | .*-(mdm9x28|framework)-r00153.1-.*  # Integrated into mainline, be careful with repeated release lines on different HW
                                   | .*-(mdm9x28|framework)-r00156.1-.*  # Integrated into mainline, be careful with repeated release lines on different HW
                                   | .*-(mdm9x28|framework|hal)-r00001.1a-.*  # Integrated into mainline, be careful with repeated release lines on different HW
                                   | .*-(mdm9x50|framework)-r00030.1-.*  # Integrated into mainline, be careful with repeated release lines on different HW
                                   | .*-(mdm9x50|framework)-r00050.4-.*  # Integrated into mainline, be careful with repeated release lines on different HW
                                   | .*-(mdm9x50|framework)-r00060.1-.*  # Integrated into mainline, be careful with repeated release lines on different HW
                                   | .*-(mdm9x50|framework)-r00080.1-.*  # Integrated into mainline, be careful with repeated release lines on different HW
                                   | .*-(mdm9x50|framework)-r00100.1-.*  # Intermediate release for LE23
                                   | .*-(mdm9x50|framework)-r00110.1-.*  # Intermediate release for LE23
                                   | .*-(mdm9x50|framework)-r00130.1-.*  # Intermediate release for LE23
                                   | .*-(mdm9x50|framework)-r00150.1-.*  # Intermediate release for LE23
                                   | .*-(mdm9x50|framework)-r00151.1-.*  # Intermediate release for LE23
                                   | .*-(mdm9x50|framework)-r10071.2-.*  # Intermediate release for LE23
                                   | .*-(sa415m|framework|hal)-r000051.1-.*  # Integrated into mainline
                                   | .*-(sa415m|framework|hal)-r00030.4-.*   # Integrated into mainline
                                   | .*-(sa415m|framework|hal)-r00055.2-.*   # Integrated into mainline
                                   | .*-(sa515m|framework|hal)-r00050.1-.*   # Integrated into mainline
                                   | .*-(sa515m|framework|hal)-thick-r00010.2-.*  # Integrated into mainline
                                   | .*-(sa515m|framework|hal)-thick-r00031.1-.*  # Integrated into mainline
                                   | .*-(sa515m|framework|hal)-thick-r00050.1-.*  # Integrated into mainline
                                   | .*-(sa515m|hal).*-r00040.1-.*                # Integrated into mainline
                                   | .*-(sa515m|hal).*-r00060.1-.*                # Integrated into mainline
                                   | .*-(imx8|framework|hal)-r00020.1-.*   # Integrated into mainline
                                   | .*-(imx8|framework|hal)-r000302.1-.*  # Integrated into mainline
                                   | .*-(imx8|framework|hal)-r00055.2-.*   # Integrated into mainline
                                   | otp-imx8-4.14.98.2.0.0_ga-3.y  # Integrated into mainline
                                   | .*-ble-.*      # bluetooth work
                                   | .*-sdktools-.*   #  SDK constructor departs from a otp-mdm9x28-2.y base
                                   | .*-pilot-.*    # GM enablement
                                   | .*-include-.*  # include-project bringup
                                   | otp-oss-.*                         # OSS builds for KW purposes
                                   )""", flags=re.VERBOSE)
DEFAULT_BRANCH_PRIORITY = 99


def parse_git_cmd(git_cmd, git_dir=None):
    '''

    :param git_cmd:
    :param git_dir:
    :return:
    '''
    if git_dir and '--git-dir' not in git_cmd:
        git_dir = os.path.realpath(git_dir)
        git_dir = r'--git-dir="{}"'.format(git_dir)

        git_cmd = git_cmd.split(' ')
        git_cmd = ' '.join([git_cmd[0], git_dir, ' '.join(git_cmd[1:])])

    return git_cmd


def filter_live_refs(repo_branch):
    '''

    :param repo_branch:
    :return:
    '''
    return_value = None
    *_, branch = repo_branch

    if FILTER_BRANCH_PATTERN.search(branch):
        print("Filtering: ", branch)
    elif re.search(r'\.y$', branch):
        return_value = branch
    else:
        print("Un-categorized branch: ", branch)

    return return_value


def filter_stable_refs(repo_branch):
    """ Remove active development lines

    :param repo_branch: list of git branches
    :return:
    """
    return_value = None
    _, branch = repo_branch

    if not re.search(r'\.y$', branch):
        return_value = branch
    elif FILTER_BRANCH_PATTERN.search(branch):
        print('Filtering: ', branch)
    else:
        print('Un-categorized branch: ', branch)

    return return_value


def filter_per_release(baseline_tuple, release_id, include_not_promoted=False):
    """

    :param baseline_tuple:
    :param release_id:
    :param include_not_promoted: add -devel- baselines
    :return:
    """
    return_value = None
    directory, baseline = baseline_tuple
    tail_pattern = r'(?:devel-)?\1*' if include_not_promoted else r'\1*'

    # We convert the release_id to include a optional 'devel' version, e.g.:
    #  otp-mdm9x28-2.y -> otp-mdm9x28-(?:devel-)?2.*
    release_pattern = re.sub(r'((?:\d+\.)+)y$', tail_pattern, release_id)

    if re.match(release_pattern, baseline):
        return_value = (directory, baseline)
    else:
        print("Unmatched baseline: {baseline} for release: {release}".format(\
               release=release_id,\
               baseline=baseline))

    return return_value


def get_manifest_file(branch, gitdir):
    """"

    :params branch: git reference
    :params gitdir: git directory
    :return:
    """
    dirname = os.path.basename(os.path.dirname(gitdir))

    manifests = get_manifest_file_options(branch, dirname)

    for manifest in manifests:
        print("Trying manifest branch '{}' for '{}' in '{}'".format(branch, manifest, dirname))
        cmd = git_show_file(branch, manifest, gitdir)
        try:
            output = execute_cmd(cmd)
            with io.StringIO(output) as manifest_file:
                return ET.parse(manifest_file)
        except CalledProcessError:
            pass

    return


def get_manifest_file_options(branch, gitdir):
    """ Based on a branch reference calculate its manifest format

    :params branch: git reference
    :params gitdir: git directory
    """
    if re.match(r'origin/otp-hal(-.*){0,2}-\d+.', branch):
        manifests = [HAL_MANIFEST_FILE_NAME]
    elif re.match(r'origin/otp-framework(-.*){0,2}-\d+.', branch) and 'framework' in gitdir:
        # Now that otp-framework-2.y we need two components to know which
        # repo is being used besides the branch
        manifests = [FRAMEWORK_MANIFEST_FILE_NAME]
    else:
        # If no direct match withing the branch name, look for physical files
        manifests = [MANIFEST_FILE_NAME, HAL_MANIFEST_FILE_NAME, FRAMEWORK_MANIFEST_FILE_NAME]

    return manifests


def git_show_file(branch, file_f, manifest_git_dir):
    """

    :param branch:
    :param file_f:
    :param manifest_git_dir:
    :return:
    """
    git_show_file_cmd = 'git show {branch}:{file_f}'.format(branch=branch, file_f=file_f)
    git_show_file_cmd = parse_git_cmd(git_show_file_cmd, manifest_git_dir)

    return git_show_file_cmd


def get_branch_priority_map():
    """Items listed on top of the list have priority over those in the bottom

    :return:
    """
    branch_priority_list = [
        'otp-imx8-3.y',
        'otp-imx8-sa515m-le-2-1-3.y',
        'otp-sa415m-3.y',
        'otp-sa515m-le-2-1-3.y',
        'otp-host-3.y',
        'otp-toolchain-imx8-3.y',
        'otp-mdm9x28-2.y',
        'otp-mdm9x28-le-2-4-2.y',
        'otp-mdm9x28-le-2-4-2.34.y',
        'otp-mdm9x50-2.y',
        'otp-sa415m-sop-3.y',
        'otp-sa415m-sop2-3.y',
        'otp-sa415m-sop3-3.y',
        'otp-sa415m-sop4-3.y',
        'otp-sa515m-le-2-1-sop-3.y',
        'otp-sa515m-le-2-1-sop2-3.y',
        'otp-imx8-sa515m-le-2-1-sop-3.y',
        'otp-imx8-sa515m-le-2-1-sop2-3.y',
        'otp-mdm9x28-2.50.2.y',
        'otp-mdm9x28-2.64.1.y',
        'otp-mdm9x28-2.69.0.y',
        'otp-mdm9x28-ngecall-toyota-2.y',
        'otp-mdm9x28-ngecall-aivc-2.y',
        'otp-mdm9x50-sop1-2.y',
        'otp-mdm9x50-sop-2.y',
        'otp-mdm9x28-aivc-2.y',
        'otp-host-1.y',
        'otp-1.y',
        'otp-ipth-1.y',
        'otp-1.30.2.y',
        'otp-1.13.y',
        # Integration lines
        'otp-sa515m-le-2-1-r00750.1-3.y',
        #'otp-sa415m-r00180.4-3.y',
        'otp-mdm9x28-2.64.1.16.y',
        'otp-mdm9x28-r00041.1a-2.50.2.y',
        'otp-mdm9x28-r00242.1-2.y',
        'otp-mdm9x28-r16830.1-2.69.0.y',
        'otp-mdm9x28-r16864.1-2.69.0.y',
        'otp-mdm9x28-le-2-4-r00165.3-2.y',
        'otp-mdm9x28-le-2-4-r00155.1-2.y',
        'otp-mdm9x28-r16830.1-2.64.1.y',
        'otp-mdm9x28-hmc-r16839.6-2.y',
        'otp-imx8-sa515m-le-2-1-r00750.1-3.y',
        #'otp-imx8-r00180.4-3.y',
        'otp-imx8-5.4.70-2.3.11-3.y',
        'otp-mdm9x50-r00260.1-2.y',
        'otp-mdm9x50-r15123.2-sop-2.y',
        'otp-mdm9x50-r15134.1-sop-2.y',
        'otp-host-bionic-beaver-3.y',
        'otp-host-focal-fossa-3.y',
        'otp-host-glib-3.y',
        'otp-host-glib-nxp-3.y',
        'otp-host-glib-qc-3.y',
        # Release Candidate lines for baseline + fix
        'otp-sa415m-rc-3.y',
        'otp-sa515m-le-2-1-rc-3.y',
        'otp-imx8-sa515m-le-2-1-rc-3.y',
        'otp-mdm9x28-rc-2.50.2.y',
        'otp-mdm9x28-rc-2.64.1.y',
        'otp-mdm9x50-rc-2.y',
        # temporal specific CI Integration line for Tensor
        'tensor-gm-otp-sa515m-le-2-1-c3-3.y',
        'tensor-ramses-otp-sa515m-le-2-1-sop3-3.y',
    ]
    branch_priority_map = {release: index for index, release in enumerate(branch_priority_list)}
    return branch_priority_map


DEPENDS_PATTERN_STR = r'depends(-on)?'
REVERT_PATTERN = re.compile('This reverts commit')
# this matches LETTERS-DIGITS[, ]:
TICKET_PATTERN = re.compile(r'^[A-Z0-9]+-[1-9]\d*([\s,]+\w+-[1-9]\d*)*\s*:', re.IGNORECASE)
LEGACY_TICKET_PATTERN = re.compile(r'ticket[-_]id:', re.IGNORECASE)
BUILD_OPTIONS_PATTERN = re.compile(r'flags:', re.IGNORECASE)
SYNERGY_TICKET_PATTERN = re.compile(r'([a-zA-Z]+_*[a-zA-Z]+#\d+)')


def get_ticket_list(line):
    """

    :param line:
    :return:
    """
    return_value = []

    # ticket_pattern looks for jira format
    index = 0 if TICKET_PATTERN.match(line) else -1
    tickets = line.split(':')[index]
    return_value.extend(re.findall(TICKET_FORMAT_PATTERN, tickets))

    return return_value


def get_download_type(current_revision: Revision, related_changes: RelatedChangesInfo):
    """ Given a revision and its related changes calculate the behaviour for the repo command

    @param current_revision:
    @param related_changes:
    @return:
    """
    if current_revision.is_merge_commit:  # A) Merge commit cannot be cherry-picked
        repo_download_type = 'checkout'
    elif related_changes.changes:  # B) If it has related changes we need to checkout
        repo_download_type = 'checkout'
    else:
        repo_download_type = 'cherry-pick'

    return repo_download_type
