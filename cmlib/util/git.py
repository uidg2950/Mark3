#!/usr/bin/python
"""
# ******************************************************************************
# *
# * (c) 2013-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename: util/git.py
# *
# * Description:
# *
# ******************************************************************************
"""
import os
import re
from datetime import datetime

from cmlib.repo.util import parse_git_cmd
from cmlib.util.sanitize import sanitizeString
from cmlib.util.util import execute_cmd, COMMIT_HASH_PATTERN


def clone(git_dir, folder, url):
    """

    :param git_dir:
    :param folder:
    :param url:
    :return:
    """
    if not os.path.exists(git_dir):
        print('Git dir does not exists, cloning...{}'.format(git_dir))
        git_clone_cmd = 'git clone {} {}'.format(url, folder)
        execute_cmd(git_clone_cmd, verbose=True)
    else:
        # Even if the directory exists we nee to ensure the remote is the same
        git_remote_cmd = parse_git_cmd('git config remote.origin.url', git_dir)
        remote_url = sanitizeString(execute_cmd(git_remote_cmd))
        if url != remote_url:
            print("url={}".format(url))
            print("git_url={}".format(remote_url))
            raise BaseException('Requested url does not match existing cloned directory:')

def update_remote(git_dir):
    """

    :param git_dir:
    :return:
    """
    git_fetch_cmd = parse_git_cmd('git fetch origin --prune', git_dir)
    execute_cmd(git_fetch_cmd, verbose=True)


def get_branches(git_dir, remote=False):
    """

    :param git_dir:
    :param remote:
    :return:
    """
    return_value = []

    remote = '-r' if remote else ''
    get_remote_cmd = parse_git_cmd('git remote -v', git_dir)
    remote_url = execute_cmd(get_remote_cmd, verbose=True)
    remote_url = re.split(r'\s+', remote_url)[-3]
    remote_url = remote_url.split(':')[-1]
    remote_url = remote_url[1:] if remote_url.startswith('/') else remote_url

    git_remote_branch_cmd = parse_git_cmd('git branch {}'.format(remote), git_dir)
    remote_branches = execute_cmd(git_remote_branch_cmd, verbose=True)

    for branch in remote_branches.splitlines():
        return_value.append((git_dir, remote_url, sanitizeString(branch)))

    return return_value


def get_latest_commit(project, branch):
    """

    :param project:
    :param branch:
    :return:
    """
    git_cmd = 'git ls-remote buic-scm:{} refs/heads/{}'.format(project, branch)
    latest_commit = execute_cmd(git_cmd, verbose=True)
    latest_commit = latest_commit.split()
    return latest_commit[0]


def get_commit_date(git_dir, commit='HEAD'):
    """

    :param git_dir: Directory pointing to .git metadata
    :param commit: git reference
    :return:
    """
    return_value = None

    # Sanitize entries
    if not git_dir:
        return return_value

    # ct: committer date, UNIX timestamp
    git_cmd = 'git show -s --format=%ct {ref}'.format(ref=commit)
    get_remote_cmd = parse_git_cmd(git_cmd, git_dir)
    timestamp = execute_cmd(get_remote_cmd, verbose=True)
    timestamps = timestamp.splitlines()

    return_value = [datetime.fromtimestamp(int(timestamp)) for timestamp in timestamps]

    return return_value


def git_subject(manifest_dir):
    """

    :param manifest_dir:
    :return:
    """
    git_subject_cmd = 'git --git-dir={0} log --format=%s -n 1'.format(manifest_dir)
    subject = execute_cmd(git_subject_cmd, verbose=True)
    return subject

def git_date(manifest_dir):
    """
    Returns the date of the latest commit.

    """
    git_date_cmd = 'git --git-dir={0} log -1 --format=%ad'.format(manifest_dir)

    str_date = execute_cmd(git_date_cmd, verbose=True)
    return str_date


def git_checkout(directory, branch, tree=None, tag=None):
    """

    :param directory:
    :param branch:
    :param tree:
    :param tag:
    :return:
    """
    if tree:
        tree = '--work-tree={}'.format(tree)
    else:
        tree = ''

    reference = 'refs/tags/{}'.format(tag) if tag else 'origin/{}'.format(branch)
    if tag:
        git_checkout_cmd = 'git {1} checkout {0}'.format(reference, tree)
    else:
        git_checkout_cmd = 'git {2} checkout -b {0} {1}'.format(branch, reference, tree)

    git_checkout_cmd = parse_git_cmd(git_checkout_cmd, directory)

    execute_cmd(git_checkout_cmd, verbose=True)

def git_fetch_tags(directory):
    """"
    fetches remote tags
    """
    git_fetch_tags_cmd = parse_git_cmd('git fetch origin --tags --prune', directory)
    execute_cmd(git_fetch_tags_cmd, verbose=True)

def git_fetch_reset(directory):
    """Reset and update repository

    :param directory:
    :return:
    """
    git_fetch = parse_git_cmd('git fetch origin --prune', directory)
    git_reset = parse_git_cmd('git reset --hard HEAD', directory)
    execute_cmd(git_fetch, verbose=True)
    execute_cmd(git_reset, verbose=True)

def git_describe(directory):
    """

    :param directory:
    :return:
    """
    # Obtaining tag description
    git_diff = 'git --git-dir={0} describe'.format(directory)
    return execute_cmd(git_diff, verbose=True)


def git_tag(directory, tag_name):
    """

    :param directory:
    :param tag_name:
    :return:
    """
    # tag_name:  Name of the tag. e.g. tag_v1
    # Creating and pushing a new tag
    git_tag_cmd = 'git --git-dir={0} tag -a {1} -m "{1}"'.format(directory, tag_name)
    git_push_tag_cmd = 'git --git-dir={} push origin {}'.format(directory, tag_name)
    execute_cmd(git_tag_cmd, verbose=True)
    execute_cmd(git_push_tag_cmd, verbose=True)


def revision_allows_changes(revision):
    """ Checks if the revision does accept pushes """
    return not(COMMIT_HASH_PATTERN.match(revision) or revision.startswith('refs/tags/'))
