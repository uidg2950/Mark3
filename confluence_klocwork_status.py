#!/usr/bin/python
"""
# ******************************************************************************
# *
# * (c) 2013-2025 Continental Automotive Systems, Inc., all rights reserved
# * (c) 2025-2026 Aumovio, SE., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename: confluence_klocwork_status.py
# *
# * Description: Creates a confluence page with node utilization
# *
# ******************************************************************************
"""
import html
import re
import sys

from datetime import datetime

from urllib.error import HTTPError
from cmlib.confluence.klockwork_status import PAGE_TEMPLATE, ROW_TEMPLATE, RIGHT_SPAN_TEMPLATE
from cmlib.confluence.query import Query as Confluence_Query
from cmlib.confluence.util import USER_MACRO, write_confluence
from cmlib.documents.package_owner_report import exclude_uuid
from cmlib.gerrit.command import GerritCommand
from cmlib.gerrit.util import get_owners
from cmlib.kw.query import KlocworkQuery
from cmlib.kw.util import filter_open_issues, filter_klocwork_modules
from cmlib.util import util
from cmlib.util.util import FUNCTIONAL_USERS
from cmlib.util.util import confluence_css_style as css_style


def remove_build_reference(url):
    """ Remove the  build reference from the urls o newer builds do not cause new """
    return re.sub(r'build:(?:%20)*[\.\w\d-]+(?:%20)+', '', url, re.IGNORECASE)


def main():
    """ Entry Point """
    # Command line arguments
    kw_server = sys.argv[1]  # e.g.: zuasxxxx.zu.mx.conti.de:8098
    kw_project = sys.argv[2]  # e.g.: ETP_Vehicle_Micro or Training_GDL
    release_id = sys.argv[3]  # otp-mdm9x28-2.y

    # Global variables
    date = datetime.now().strftime("%Y-%m %b")
    klocwork_map = dict()
    total_issues = 0
    total_module_issues_id = []  # holds the id for all the issues so we can compare against modules

    # Main execution

    # Retrieve KW issues
    # Create the ser of queries to be executed
    queries = list()
    klocwork_query = KlocworkQuery(kw_project, kw_server, None)
    queries.append(klocwork_query.get_query('C & C++', all_issues=True))
    queries.append(klocwork_query.get_query('Misra mandatory', all_issues=True))
    modules = klocwork_query.current_modules()

    # Filter modules based on Telematics heuristics
    modules = filter(filter_klocwork_modules, modules)
    modules = sorted(modules, reverse=False)
    total_modules = len(modules)
    for index, module_obj in enumerate(modules):
        module_name = module_obj.name
        util.header2("MODULE: {0} [{1}/{2}]".format(module_name, index + 1, total_modules))
        klocwork_map.update({module_name: dict()})

        for category_queries in queries:
            title = category_queries[0]
            for query in category_queries[1:]:
                mod_query = "module:+'{0}' {1}".format(module_name, query)
                issues_per_module = klocwork_query.search(query=mod_query)
                open_issues_list = list(filter(filter_open_issues, issues_per_module))
                total_issues += len(open_issues_list)
                total_module_issues_id.extend(open_issues_list)

                # Create a map with all the issues
                klocwork_map[module_name].update({title: open_issues_list})

    # Print all the information
    util.header2('Generate HTML report')
    rows = ""

    # Prepare to check for module owners
    query = Confluence_Query()
    gerrit_command = GerritCommand()
    userkey_map = dict()
    for module, filters in sorted(klocwork_map.items()):
        module_name = html.escape(module)
        modules_issues_count = 0
        count_row = []
        issue_ids_row = []
        owners_list = []

        # Retrieve
        parent_module_name = '/' + module_name.split('--')[0]
        projects = gerrit_command.list_projects(regex=parent_module_name)

        # collect all possible owners
        package_owners = []
        for project in projects:
            project_owners = get_owners(gerrit_command, project, exclude_uuid)
            package_owners.extend(project_owners)

        if not package_owners:
            print('ERROR: not able to calculate owners for {}'.format(parent_module_name))

        # Not fill the user keys, skip automation users
        for package_owner in filter(lambda x: x.username not in FUNCTIONAL_USERS, package_owners):
            username = package_owner.username

            # Update the global map
            if package_owner.username not in userkey_map:
                try:
                    confluence_user = query.get_user(username)
                except HTTPError:
                    print("Problems getting information for {username}".format(username=username))
                    confluence_user = ''

                if confluence_user:
                    userkey_map.update({username: confluence_user.userKey})

            # All the owners tags
            if username in userkey_map:
                owners_list.append(USER_MACRO.format(userkey=userkey_map[username]))
            else:
                print("Skipping for {}...".format(username))
        owners_str = '<br />'.join(owners_list)

        for filter_name, issues_list in sorted(filters.items()):
            filter_issues_count = len(issues_list)
            modules_issues_count += filter_issues_count

            escaped_filter_name = html.escape(filter_name)
            count_row.append(RIGHT_SPAN_TEMPLATE.format(escaped_filter_name, filter_issues_count))

            for issue in issues_list:
                escaped_url = issue.url
                escaped_url = escaped_url.replace(" ", '%20')
                escaped_url = escaped_url.replace("'", '%27')
                escaped_url = remove_build_reference(escaped_url)

                escaped_url = '<a href="{url}">{id}</a>'.format(id=issue.id, url=escaped_url)
                issue_ids_row.append(escaped_url)

        count_row = '<br />'.join(count_row)
        issue_ids_row = ', '.join(issue_ids_row)

        if modules_issues_count:
            rows += ROW_TEMPLATE.format(name=module_name, count=count_row,
                                         issue_ids=issue_ids_row, owners=owners_str)
        else:
            print('No issues found for {}'.format(module_name))

    html_content = PAGE_TEMPLATE.format(title=kw_project, style=css_style, td_rows=rows,
                                        total_issues=total_issues)

    util.header2('Writing to confluence')
    parent_page = 'Klocwork Status ({release})'.format(release=release_id)
    confluence_page_title = '{parent_page} {date}'.format(parent_page=parent_page, date=date)

    util.header2('Writing to confluence')
    write_confluence(confluence_page_title, html_content, parent_page)


if __name__ == '__main__':
    main()
