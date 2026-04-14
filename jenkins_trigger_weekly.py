#!/usr/bin/python
# *****************************************************************************
# *
# * (c) 2016-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:  jenkins_trigger_weekly.py
# *
# * Description:  This python file creates an official OTP-1.Y release Weekly.
# *
# ****************************************************************************
import os
import re
import sys
import subprocess

from cmlib.util import util
from cmlib.jenkins.query import JenkinsAPI
from cmlib.util import git

def increase_minor(version):
    """

    :type version: str
    :param version:
    :return:
    """

    version_split = version.split('.')
    if len(version_split) != 4 and len(version_split) != 3:
        raise BaseException('Versions are based on n.n.n.n or n.n.n')
    base = version_split[0:-2]
    # with each minor increase the rebuild number has to be set to 0
    minor = int(version_split[-2])
    minor = "{0}".format(minor + 1)
    # with each minor increase the rebuild number has to be set to 0
    rebuild = "0"
    base.append(minor)
    base.append(rebuild)
    return '.'.join(base)

def increase_rebuild(version):
    """

    :type version: str
    :param version:
    :return:
    """

    version_split = version.split('.')
    if len(version_split) != 4 and len(version_split) != 3:
        raise BaseException('Versions are based on n.n.n.n or n.n.n')
    base = version_split[0:-1]
    rebuild = int(version_split[-1])
    rebuild = "{0}".format(rebuild + 1)
    base.append(rebuild)
    return '.'.join(base)

# command line arguments
PROJECT = sys.argv[1]
release_id = sys.argv[2]
job_name = sys.argv[3]
new_version = sys.argv[4] if len(sys.argv) == 6 else None
modem_tag = sys.argv[5] if len(sys.argv) == 6 else None

# These values should come from cmd line
build_rpm = "true"
push_results = "true"

# In case of conmod-sa515-<VARIANT>-3.y
if 'conmod-sa515m' in release_id:
    PROJECT = 'otp'

# Get information from project manifest
manifest_folder = 'manifest'
manifest_git_dir = os.path.join(manifest_folder, '.git')
manifest_name = 'p1/project/{}/manifest'.format(PROJECT)
manifest_url = 'buic-scm:/{}'.format(manifest_name)

git.clone(manifest_git_dir, manifest_folder, manifest_url)
git.update_remote(manifest_git_dir)

# There's a bug in here: we're not validating branch with the same name in
# multiple repositories
util.header2('get all branches from {}'.format(manifest_git_dir))
remote_branches = git.get_branches(manifest_git_dir, remote=True)

chopped_release_id = release_id.split('.y')[0]
release_branches = []
devel_branches = []
for manifest, remote_url, branch in remote_branches:
    # fixed to origin by default
    branch = branch.replace('origin/', '')
    # Everything that starts with the chopped release id and does not end
    # with a 'y'
    if re.match('^{0}\..*[^y]$'.format(chopped_release_id), branch):
        release_branches.append(branch)
    elif re.match('^..*.y$',branch):
        devel_branches.append(branch)

previous_planned = new_version
# Check if a previous baseline was created
if release_branches:
    release_branches = sorted(release_branches, key=lambda x: util.weight(x))
    latest_version = release_branches[-1]
    if new_version in release_branches or new_version is None:
        if util.get_digit_to_increase(release_id) == 'minor':
            new_version = increase_minor(latest_version)
        else:
            new_version = increase_rebuild(latest_version)
else:
    print('There are no previous versions')

if latest_version:
    print('latest_version={}'.format(latest_version))
print('new_version={}'.format(new_version))

build_notes = '{0} Weekly auto-triggered build based on {1}'.format(new_version, release_id)
if new_version != previous_planned and previous_planned is not None:
    build_notes += ' instead of planned {0}'.format(previous_planned)
    print('WARNING: triggered {0} instead of {1}'.format(new_version, previous_planned))

parameters = {
    'NEW_VERSION': new_version,
    'BUILD_RPM': build_rpm,
    'PUSH_RESULTS': push_results,
    'BUILD_NOTES': build_notes,
}

# Modem tag might not be planned, so we leave the value empty for the next pipeline calculation
if modem_tag:
    parameters['MODEM_TAG'] = modem_tag

# Development or Release from mdm9x28?
# Exclusively for mdm9x28
if release_id == "otp-mdm9x28-2.y":
    to_replace = str(release_id.split("-")[-1])
    upright_branch = str(release_id.replace(to_replace,"rc-"+to_replace))
    util.header("Verifying Release Branch {}".format(upright_branch))
    rel_changes = []

    if upright_branch in devel_branches:
        util.header2("checkout for {}".format(upright_branch))
        git.git_fetch_reset(manifest_git_dir)
        git.git_checkout(manifest_git_dir, upright_branch)
        # Is there something new?
        try:
            tag_describe = git.git_describe(manifest_git_dir)
            # Normalizing tag_describe string
            tag_describe = tag_describe.strip()
        except subprocess.CalledProcessError:
            tag_describe = None

        if tag_describe is None:
            util.warning("No previous tag not found in {}. This is the First Release Candidate!".format(upright_branch))
            # tagging
            git.git_tag(manifest_git_dir,new_version)
            base_version = "-".join(upright_branch.split('-')[-2:])
            parameters.update({'BASE_VERSION': base_version})
        elif tag_describe == latest_version:
            util.warning("No changes detected in {}, Therefore a Development Build will be created".format(upright_branch))
            replace_for_dev = str(new_version.split("-")[-1])
            new_dev_version = str(new_version.replace(replace_for_dev, "devel-" + replace_for_dev))
            parameters['NEW_VERSION'] = new_dev_version  # e.g otp-mdm9x28-devel-2.x.y.z
            parameters.update({'BASE_VERSION': "2.y"})
        elif tag_describe != latest_version:
            util.warning("Changes detected in {}, Therefore a Release Candidate will be created".format(upright_branch))
            git.git_tag(manifest_git_dir, new_version)
            base_version = "-".join(upright_branch.split('-')[-2:])
            parameters.update({'BASE_VERSION': base_version})
    else:
        util.header2("No {} branch available".format(upright_branch))

util.header('Starting Weekly job')
with JenkinsAPI() as jenkins_query:
    print('Start {}'.format(job_name))
    jenkins_query.trigger_parametrized_job(job_name, parameters)
