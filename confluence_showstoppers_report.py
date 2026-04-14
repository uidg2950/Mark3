#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2013-2020 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:
# *           confluence_showstoppers_report.py
# *
# * Description: Provide the list of showstoppers available
#                blocking the releases
# *
# *****************************************************************************
"""
import os
from datetime import datetime
from time import mktime
import pandas as pd

from cmlib.confluence.util import write_confluence
from cmlib.jira.query import Query
from cmlib.jira.util import get_platform_from_release
from cmlib.util import util
from cmlib.util.util import confluence_css_style, showstoppers_template, header2, debug, issue_macro
from cmlib.confluence.query import Query as Confluence_Query

try:
    BUIDIR = os.environ['BUIDIR']
    SCRDIR = os.environ['SCRDIR']
    DOCDIR = os.environ['DOCDIR']
except KeyError:
    raise BaseException('Environment not set')


def main():
    releases = ['otp-mdm9x28-2.y', 'otp-mdm9x50-2.y', 'otp-sa415m-3.y', 'otp-sa515m-thick-3.y']
    header2('Read tickets from Jira')
    jira_querier = Query()

    jira_ticket = {
        'Ticket id': [],
        'Platform': [],
        'Summary': [],
        'Status Summary': [],
        'Creation Date': [],
        'Last Update Date': [],
        'Severity': [],
        'Domain': [],
        'Affects Version': [],
        'Responsible Project': [],
    }

    for release in releases:
        debug('Appending Open showstoppers from {}'.format(release))
        showstoppers = jira_querier.get_blocking_issues(release=release)
        for ticket in showstoppers:
            ticket_id = ticket.get_display()
            jira_ticket['Ticket id'].append(issue_macro.format(ticket=ticket_id))
            platform_name = get_platform_from_release(release)
            jira_ticket['Platform'].append(platform_name)
            summary = ticket.get_summary()
            jira_ticket['Summary'].append(summary)
            status_summary = ticket.get_status_summary()
            status_summary = "<br />".join(status_summary.split("\r\n")) if status_summary else ""
            jira_ticket['Status Summary'].append(status_summary)
            creation_date = ticket.get_creation_date_struct()
            creation_date = \
                datetime.fromtimestamp(mktime(creation_date)).strftime('%b %d %Y')
            jira_ticket['Creation Date'].append(creation_date)
            last_update_date = ticket.get_update_date_struct()
            last_update_date = \
                datetime.fromtimestamp(mktime(last_update_date)).strftime('%b %d %Y')
            jira_ticket['Last Update Date'].append(last_update_date)
            severity = ticket.get_severity()
            jira_ticket['Severity'].append(severity)
            domain = ticket.get_domain()
            jira_ticket['Domain'].append(domain)
            if ticket.get_affects_versions():
                affects_version = ','.join(ticket.get_affects_versions())
            else:
                affects_versions = ""
            jira_ticket['Affects Version'].append(affects_version)
            responsible_organization = ticket.get_responsible_organization()
            jira_ticket['Responsible Organization'].append(responsible_organization)

    table = pd.DataFrame(jira_ticket, columns=['Ticket id', 'Summary', 'Status Summary', 'Creation Date',
                                               'Last Update Date', 'Severity', 'Platform', 'Domain', 'Affects Version',
                                               'Responsible Organization'])
    table.sort_values(by='Creation Date', inplace=True, ascending=False)
    # Enable pandas max width cell content
    pd.set_option('display.max_colwidth', -1)
    html_content = table.to_html(index=False)
    content = showstoppers_template.format(style=confluence_css_style, html=html_content)
    # Characters escaped from jira tickets macro
    content = content.replace('&lt;', '<').replace('&gt;', '>').replace('\n', ' ')

    util.header2('Writing to confluence')
    confluence_page = 'Showstoppers'
    write_confluence(confluence_page, content)


if __name__ == '__main__':
    main()

