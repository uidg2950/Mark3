#!/usr/bin/python
"""(c) 2013-2019 Continental Automotive Systems, Inc., all rights reserved.

All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
Any reproduction of this material without written consent from
Continental Automotive Systems, Inc. is strictly forbidden.

Filename: git_merge_tracker_generator.py

Description: This python file generates a single web page excel table with the changes in synergy
baselines compared
"""
import os
import re
import subprocess
import sys
import json
import operator
import time

from cmlib.util import util
from cmlib.util.rn_utils import parse_change_log
from cmlib.documents.file_tracker import FileTrackerDocument
from cmlib.documents.merge_tracker import OTPMergeTrackerDocument

try:
    BUIDIR = os.environ['BUIDIR']
    SCRDIR = os.environ['SCRDIR']
    DOCDIR = os.environ['DOCDIR']
except KeyError:
    raise BaseException("ERROR: environment not set")


def main():
    """

    :return:
    """

    # Command-line arguments
    change_log_path = sys.argv[1]
    baseline = sys.argv[2]
    project_name = sys.argv[3]
    previous_baseline = sys.argv[4]
    filter_component = sys.argv[5] if len(sys.argv) > 5 else None

    util.header("PARSING ALL INCLUDED CHANGES FROM continental-corporation.com")
    change_doc_list = parse_change_log(change_log_path, baseline)

    if not change_doc_list:
        util.warning("{} is empty".format(change_log_path))

    conti_change_doc_list = []
    external_change_doc_list = []

    for change in change_doc_list:
        # Changes are not being treated as 'ticket' unit but 'commit'
        author = change[5]
        if re.match(r'.*@(conti|wipro)', author, flags=re.IGNORECASE):
            conti_change_doc_list.append(change)
        else:
            external_change_doc_list.append(change)

    util.header("GENERATING DOCUMENT for CONTINENTAL changes")
    template_doc = util.find_path(util.cmlib_dir, 'generic_template.html')

    tracker = OTPMergeTrackerDocument(template_doc, project_name, baseline, previous_baseline)
    multiple_rows = []
    for change in sorted(conti_change_doc_list, key=operator.itemgetter(0), reverse=True):
        date = time.strftime("%m-%d-%y %H:%M:%S", change[0])
        baseline = change[1]
        change_id = change[2]
        component = change[4]
        author = change[5]
        tasks = change[6]
        commit_msg = change[7].splitlines()[0] + ' ...' if len(change[7]) else change[7]

        if filter_component and filter_component != 'null':
            component = component.split('/')[-1]
            if filter_component == component.strip():
                row = tracker.get_row_txt(date, change_id, component, author, tasks, commit_msg)
                multiple_rows.append(row)
        else:
            row = tracker.get_row_txt(date, change_id, component, author, tasks, commit_msg)
            multiple_rows.append(row)

    tracker.insertTable(multiple_rows)

    if conti_change_doc_list:
        tracker.save_template(DOCDIR)
    else:
        util.warning("No changes were found in conti_change_doc_list")

    util.header("GENERATING DOCUMENT for EXTERNAL changes")
    if external_change_doc_list:
        external = OTPMergeTrackerDocument(template_doc, project_name, baseline)
        multiple_rows = []
        for change in reversed(external_change_doc_list):
            try:
                date = time.strftime("%b-%d-%y %H:%M:%S", change[0])
                baseline = change[1]
                change_id = change[2]
                component = change[4]
                author = change[5]
                tasks = change[6]
                commit_msg = change[7].splitlines()[0] + ' ...' if change[7] else ''
                row = external.get_row_txt(date, change_id, component, author, tasks, commit_msg)
                multiple_rows.append(row)
            except IndexError as index_error:
                print(change)
                raise index_error

        external.insertTable(multiple_rows)

        # save document
        save_to = "NonContinentalChanges.html"
        external.save_template(DOCDIR, save_to)
        util.header("Saving document: {0}".format(save_to))

    if os.name != 'nt':
        util.header("GENERATING DOCUMENT for CONTINENTAL File Changes")
        file_tracker = FileTrackerDocument(template_doc, project_name, baseline)
        commit_decoder = json.JSONDecoder()
        commit_cmd = "ssh buic-scm gerrit query --current-patch-set --files \"{0}\" --format=JSON"

        file_list = []
        for change in reversed(conti_change_doc_list):
            commit_id = re.sub("commit ", "", change[6])
            commit_id = (commit_id.split(" "))[0]
            commit_id = ''.join(commit_id.splitlines())
            commit_id = commit_id.replace('<br/>', '')
            cmd = commit_cmd.format(commit_id)
            cmd_output = subprocess.check_output(cmd, shell=True, universal_newlines=True)

            full_commit_info = cmd_output.splitlines()
            if len(full_commit_info) > 1:
                commit_info = commit_decoder.decode(full_commit_info[0])

                file_info = commit_info["currentPatchSet"]["files"]
                for a_file in file_info:
                    if util.COMMIT_MSG_PATH not in a_file["file"]:
                        single_file_info = [time.strftime("%b-%d-%Y %H:%M:%S", change[0]),
                                            a_file["file"], change[2], change[5], change[4]]
                        print(single_file_info)
                        file_list.append(single_file_info)

        if len(file_list) > 0:
            file_rows = []
            for file in file_list:
                print(file)
                row = file_tracker.get_row_txt(file[0], file[1], file[2], file[3], file[4])
                file_rows.append(row)

            file_tracker.insertTable(file_rows)
            file_tracker.save_template(DOCDIR, "File_Tracker.html")


if __name__ == '__main__':
    main()
