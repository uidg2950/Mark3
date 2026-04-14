#!/usr/bin/python
# *****************************************************************************
# *
# *  (c) 2017-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename: change_tracker.py
# * Description:
# *     This python file generates an xlsx with a list of changes from a week
# *     ago
# *     build_warnings/errors.txt
# *     This script needs xlsxwriter installed with:  pip3 install xlsxwriter
# *****************************************************************************
import os
import sys
import re
import urllib
from datetime import datetime
# Prepare environment
from cmlib.repo.manifest import Manifest
from cmlib.repo.util import filter_live_refs, TICKET_PATTERN, get_ticket_list
from cmlib.repo.util import get_manifest_file
from cmlib.util.git import get_branches
from cmlib.gerrit.command import GerritCommand
from cmlib.util.manifest import Repository
from cmlib.util import util,sanitize
from cmlib.documents.weekly_tracker_report import *
from cmlib.repo.util import LEGACY_TICKET_PATTERN
from cmlib.jira.util import TICKET_FORMAT_PATTERN as jira_ticket_pattern
from cmlib.jira.query import Query

from datetime import timedelta

try:
    buidir = os.environ['BUIDIR']
    scrdir = os.environ['SCRDIR']
    docdir = os.environ['DOCDIR']
except KeyError:
    raise BaseException("ERROR: environment not set")

job_name = util.get_job_name()

# Command line arguments
project = sys.argv[1]                # e.g. otp

# Global variables
remote_branches = []
util.header('Download {} manifests'.format(project))
otp_repo = Repository('manifest', 'p1/project/otp/manifest')
framework_repo = Repository('framework', 'p1/project/otp-framework/manifest')
hal_repo = Repository('hal', 'p1/project/otp-hal/manifest')
host_repo = Repository('otp-host', 'p1/project/otp-host/manifest')
repositories = [otp_repo, framework_repo, hal_repo, host_repo]
days = 7
properties_file = job_name + ".properties"

# Get information from project manifest
for repo in repositories:
    repo.download_manifest()
    # There's a bug in here: we're not validating branch with the same name in multiple repositories
    util.header2('get all branches from {}'.format(repo.git_dir))
    remote_branches.extend(get_branches(repo.git_dir, remote=True))

util.header3('get alive branches')
remote_live_branches = list(filter(filter_live_refs, remote_branches))
for remote_live_branch in remote_live_branches:
    print(remote_live_branch)

util.header3('get manifests files')
manifest_dic = dict()
for git_dir, project, remote_live_branch in remote_live_branches:
    branch = remote_live_branch.split('/')[-1]
    manifest_file = get_manifest_file(remote_live_branch, git_dir)

    with Manifest(manifest_file, project, branch) as manifest_obj:
        manifest_dic.update({branch: manifest_obj})

util.header3("Get all merged changes in gerrit since a week")
gerrit_command = GerritCommand()
merged_changes = gerrit_command.get_merged_changes_since(days=days, flags=['MESSAGES'])

util.header3("Filtering only otp changes")
platform_merged_changes = dict()
for merged in merged_changes:
    # Verify the merge date
    for comment in merged.messages:
        if 'successfully merged' in comment.message:
            merge_date = re.sub('\.0+$', '', comment.date)
            merge_date = datetime.strptime(merge_date, '%Y-%m-%d %X')

    match = False
    for manifest_name, manifest in manifest_dic.items():
        for project_name, project in manifest.projects.items():
            if merged.project == project_name and merged.branch == project.revision and merge_date > datetime.now() - timedelta(days=days):
                change_link = util.gerrit_url + '/#/c/' + str(merged._number)
                commit = gerrit_command.get_commit(merged.change_id, merged.project, merged.branch)
                for commit_msg_line in commit.message.splitlines():
                    if TICKET_PATTERN.match(commit_msg_line) or LEGACY_TICKET_PATTERN.match(commit_msg_line):
                        ticket_cell = ''
                        ticket_list = get_ticket_list(commit_msg_line)
                        for ticket in ticket_list:
                            ticket_cell += '\n' + ticket

                        if ticket_cell:
                            if ticket_cell in platform_merged_changes:
                                new_row = platform_merged_changes[ticket_cell]
                                new_row[4] += '\n' + merged.project
                                new_row[5] += '\n' + merged.branch
                                new_row[6] += ' \n ' + change_link
                                if manifest_name not in new_row[9]:
                                    new_row[9] += '\n' + manifest_name
                            else:
                                new_row = [ticket_cell, '', '', '', merged.project, merged.branch, change_link,
                                           commit.author['name'], merge_date, manifest_name]
                            platform_merged_changes.update({ticket_cell: new_row})

                match = True

            if match:
                break
        if match:
            break

util.header3("Get tickets description")
jira_querier = Query()
for tickets_name, row in platform_merged_changes.items():
    for ticket in re.findall(jira_ticket_pattern, tickets_name):
        try:
            cr_info = jira_querier.get_ticket_info(ticket)
            row[1] += cr_info.summary + '\n'
            row[2] += cr_info.issuetype.name + '\n'
        except urllib.error.HTTPError:
            util.warning("Communication error with jira server")
        except AttributeError:
            util.warning("Fields not defined for " + ticket)
    platform_merged_changes.update({tickets_name: row})

util.header3("Creating merge tracker list document")
report = TrackerReport(platform_merged_changes)
baseline_dir = os.path.join(docdir, 'Merge_tracker')
baseline_dir = sanitize.sanitizePath(baseline_dir)
timestamp = datetime.now().strftime('W%W_%Y-%A-%H%M%S')
filename = r"TP_SI_Weekly_Changes_Tracker_{0}.xlsx".format(timestamp)
save_to = os.path.join(baseline_dir, filename)
if not os.path.exists(baseline_dir):
    print("Creating directory {0}".format(baseline_dir))
    os.mkdir(baseline_dir)

report.create_report(save_to)

util.header("PROMOTE ENV VARIABLES")
with open(properties_file, "w") as properties:
    properties.write('SPREADSHEET_NAME=' + filename)
