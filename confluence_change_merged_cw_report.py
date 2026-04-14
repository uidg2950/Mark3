#!/usr/bin/python
"""
# ******************************************************************************
# *
# * (c) 2020-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:    confluence_change_merged_cw_report.py
# *
# * Description:    Tracks changes in Confluence by a Gerrit hook
# *
# ******************************************************************************
"""
import html
import sys
import datetime
from datetime import datetime

from pymongo import MongoClient

from cmlib.confluence.change_merged.change_merged import ChangeMerged
from cmlib.confluence.change_merged.util import write_confluence, get_page_name, get_weeks_in_year
from cmlib.gerrit.command import GerritCommand
from cmlib.util import util
from cmlib.util.util import mongo_server


def confluence_me(event_type, year_str, calendar_weeks, change_merged):
    """ Uploads info to confluence

    @param event_type: created or merged
    @param year_str: 2021
    @param calendar_weeks: list of weeks to be updated
    @param change_merged: change to be inserted in triggered mode
    @return:
    """
    parent_page = '{} changes by Week {}'.format(event_type.capitalize(), year_str)
    collection = MongoClient(mongo_server)[event_type + '_changes']['changes']
    for calendar_week in calendar_weeks:
        page_name = get_page_name(event_type, calendar_week)
        write_confluence(page_name, change_merged, parent_page, mongo_collection=collection)


def main():
    """ Entry point """
    gerrit_project = sys.argv[1] if len(sys.argv) > 1 else None
    gerrit_refspec = sys.argv[2] if len(sys.argv) > 2 else None
    gerrit_change_url = sys.argv[3] if len(sys.argv) > 3 else None
    gerrit_change_owner_email = sys.argv[4] if len(sys.argv) > 4 else None
    gerrit_patchset_uploader_email = sys.argv[5] if len(sys.argv) > 5 else None
    gerrit_patchset_revision = sys.argv[6] if len(sys.argv) > 6 else None
    event_type = sys.argv[7] if len(sys.argv) > 7 else ''

    # Fixed name resources
    change_merged = None
    iso_day = datetime.today().isocalendar()
    year_str = datetime.today().strftime('%Y')
    event_type = event_type.lower()     # This needs to match the mongo collection
    *_, gerrit_change_number, gerrit_patchset_number = gerrit_refspec.split('/')

    # Sanitize unwanted symbols
    if gerrit_change_number:
        calendar_weeks = [iso_day]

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
            'patchset_revision': gerrit_patchset_revision,
        })
    else:
        # Iterate through the year
        calendar_weeks = get_weeks_in_year(iso_day[0])

    util.header2('Writing to confluence')
    confluence_me(event_type, year_str, calendar_weeks, change_merged)


if __name__ == '__main__':
    main()
