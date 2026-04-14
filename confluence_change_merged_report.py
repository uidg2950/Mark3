#!/usr/bin/python
"""
# ******************************************************************************
# *
# * (c) 2013-2020 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:    confluence_change_merged_report.py
# *
# * Description:To send the mail to the specified persons/lists.
# *             The mail will contain change log and change summary.
# ******************************************************************************
"""
import html
import sys
from datetime import datetime

from cmlib.confluence.change_merged.change_merged import ChangeMerged
from cmlib.confluence.change_merged.util import write_confluence
from cmlib.gerrit.command import GerritCommand


def main():
    """ Entry point """
    release_id = sys.argv[1]
    gerrit_project = sys.argv[2] if len(sys.argv) > 2 else None
    gerrit_refspec = sys.argv[3] if len(sys.argv) > 3 else None
    gerrit_change_url = sys.argv[4] if len(sys.argv) > 4 else None
    gerrit_change_owner_email = sys.argv[5] if len(sys.argv) > 5 else None
    gerrit_patchset_uploader_email = sys.argv[6] if len(sys.argv) > 6 else None

    # Fixed name resources
    change_merged = None
    today = datetime.today()

    # Only record the change if this is an incremental trigger
    if gerrit_refspec:
        *_, gerrit_change_number, gerrit_patchset_number = gerrit_refspec.split('/')

        # Only update the current month values
        months = [today]

        # Calculate missing information
        with GerritCommand() as gerrit_command:
            change = gerrit_command.get_change(gerrit_change_number)

        change_merged = ChangeMerged({
            'base': None,  # this value will be filled by JIRA
            'branch': change.branch,
            'change_number': gerrit_change_number,
            'patchset_number': gerrit_patchset_number,
            'committer': gerrit_change_owner_email,
            'date': change.last_updated,
            'project': gerrit_project,
            'subject': html.escape(change.subject),
            'uploader': gerrit_patchset_uploader_email,
            'change_url': gerrit_change_url,
        })
    else:
        # Iterate through the year
        months = [today.replace(day=1, month=_) for _ in range(1, today.month + 1)]

    #
    # Confluence connection
    #
    for month in months:
        date_str = month.strftime("%Y-%m %b")
        parent_name = 'Merged changes ' + month.strftime("%Y")
        page_name = 'Merged changes {date} ({release})'.format(date=date_str, release=release_id)
        write_confluence(page_name, change_merged, parent_name)


if __name__ == '__main__':
    main()
