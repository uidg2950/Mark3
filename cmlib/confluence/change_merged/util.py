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
# * Filename:    change_merged/util.py
# *
# * Description: Utilites for change_merged page generation
# *
# ******************************************************************************
"""
import json
import urllib
from datetime import datetime, timedelta, date
from itertools import takewhile

from cmlib.confluence import CONFLUENCE_URL
from cmlib.confluence.change_merged.change_merged import ChangeMerged, ChangeMergedEncoder
from cmlib.confluence.query import Query as Confluence_Query
from cmlib.confluence.change_merged import HEADER, ROW_TEMPLATE, LINE_ENDING
from cmlib.confluence.util import create_page, is_new_content
from cmlib.jira.query import Query as Jira_Query
from cmlib.jira.structures import jira_ticket
from cmlib.jira.util import readTicket, jira_server_id
from cmlib.repo.util import TICKET_PATTERN, get_ticket_list
from cmlib.util.util import header, header2
from cmlib.util.util import html_template, confluence_css_style


def count_weeks_in_year(year):
    """ Generates a range with the total number of weeks in the year"""
    last_week = datetime.today().replace(day=28, month=12, year=year)
    return range(1, last_week.isocalendar()[1])


def get_weeks_in_year(year):
    """ Generates a date collection of the iso weeks in the year """

    first_day, days_in_year = get_year_range(year)
    weeks_in_year = [first_day + timedelta(days=i) for i in range(0, days_in_year + 1, 7)]

    # Convert to iso tuples
    weeks_in_year = [day.isocalendar() for day in weeks_in_year]

    return weeks_in_year


def get_week_start(year, week):
    """ Iterates through all the days till it finds a math for the week number

    :param year: Year
    :param week: Week Number
    :return:
    """
    week_start = None

    first_day, days_in_year = get_year_range(year)
    for count in range(days_in_year + 1):
        day = first_day + timedelta(days=count)
        if week == day.isocalendar()[1]:
            week_start = day
            break

    return week_start


def get_year_range(year):
    """ Given a year get the start and total count of days

    :param year:
    :return:
    """
    first_day = date(year, 1, 1)
    last_day = date(year, 12, 31)
    days_in_year = (last_day - first_day).days

    return first_day, days_in_year


def get_week_end(week):
    """ Iterates through all the days till it finds a math for the week number

    This algorithm goes through all the days of the year by calculating its calendar week
    based on the isocalendar. When there's a match with the week parameter passed it stores
    the result in week_end keeping the last value till the end of the loop. There are some
    cycles wasted but they are worth due to the simplicity of the code.

    :param week: datetime for the target week
    :return:
    """
    week_end = None
    year, calendar_week, _ = week.isocalendar()
    first_day, days_in_year = get_year_range(year)

    for count in range(days_in_year + 1):
        day = first_day + timedelta(days=count)
        if calendar_week == day.isocalendar()[1]:
            week_end = day

    return week_end


def get_week_range(iso_day):
    """ Calculate the start and end days of the week based on a iso_day tuple

    :param iso_day: tuple of (year, week, day)
    :return: tuple of start and end dates
    """
    # %G ISO 8601 year
    # %V ISO 8601 week
    # %u ISO 8601 weekday
    year, week, _ = iso_day
    try:
        week_start = datetime.strptime(str(year) + str(week) + '1', '%G%V%u')
    except ValueError:
        # If the ISO format are not supported we need to reverse the process from
        # the input format.  Till we migrate to python 3.8 the reverse version of
        # isocalendar is not available.
        week_start = get_week_start(year, week)

    try:
        week_end = datetime.strptime(str(year) + str(week) + '7', '%G%V%u')
    except ValueError:
        # If the ISO format are not supported we need to reverse the process from
        # the input format.  Till we migrate to python 3.8 the reverse version of
        # isocalendar is not available.
        week_end = get_week_end(week_start)

    return week_start, week_end


def get_page_name(event_type, iso_day):
    """Based on a year and a calendar week calculates the start and end day

    @param event_type: Type of hook being addressed
    @param iso_day: Tuple returned by isocalendar
    @return: A String with the page title
    """
    event_type = event_type.capitalize()
    year, week, _ = iso_day
    calendar_week_format = '{0}CW{1:02d}'.format(year, week)

    # Calculate data range to present
    week_start, week_end = get_week_range(iso_day)
    separator = " - " if event_type.lower() == 'merged' else " -- "
    date_range = week_start.strftime("%d %b") + separator + week_end.strftime("%d %b")

    return "{} Changes {} ({})".format(event_type, calendar_week_format, date_range)


def create_attachment(handler, page_id):
    """ Submits a dummy attachment to the page referenced by the page_id

    :param handler: Confluence connection
    :param page_id: Numeric value representing an unique page identifier
    :return: Attachment Object
    """

    if not handler:
        handler = Confluence_Query()

    attachment_query = handler.get_attachment_url(page_id=page_id)
    if not attachment_query.results:
        print('No attachments are available, lets create the first version')
        initial_form = {
            'file': str.encode(''),
            'comment': 'Initial version',
            'minorEdit': "true",
        }
        response = handler.create_attachment(page_id=page_id, multipart_form_data=initial_form)
        print(response)
        # Recalculate the id
        attachment_query = handler.get_attachment_url(page_id=page_id)

    return attachment_query


def upload_attachment(handler, page_id, attachment_id, changes_list):
    """ Uploads a serializable objects into a json file to a Confluence page

    :param handler: Confluence connection
    :param page_id: Numeric value representing an unique page identifier
    :param attachment_id: Numeric value representing an unique attachment
    :param changes_list: Serializable list dumped by json
    :return: None
    """
    if not handler:
        handler = Confluence_Query()

    last_updated = datetime.today().strftime("%c")
    attachment_content_new = json.dumps(changes_list, cls=ChangeMergedEncoder)
    attachment_content_new_binary = str.encode(attachment_content_new)
    form_data = {
        'file': attachment_content_new_binary,  # We need to send bytes
        'comment': last_updated,
        'minorEdit': "true",
    }
    response = handler.update_attachment(page_id, attachment_id, form_data)
    print(response)


def get_attachment_contents(handler, attachments):
    """

    :param handler: Confluence connection
    :param attachments: Attachment Object
    :return: attachment_id, changes_list
    """
    attachment_id = None
    changes_list = []

    if not handler:
        handler = Confluence_Query()

    # Read previous attachments
    for attachment in attachments.results:
        attachment_id = attachment.id
        download_url = urllib.parse.urljoin(CONFLUENCE_URL, attachment.links['download'])
        attachment_str = handler.send_get(url=download_url)

        # Remove newlines, I wanted to compare old and new contents
        # Check if the result is not None AND not an empty list of dictionaries
        if attachment_str and eval(attachment_str, {}, {'null': None}):  # pylint: disable=eval-used
            attachment_str = ''.join(attachment_str.splitlines())

            #  Convert JSON attachment into a list
            changes_list = json.loads(attachment_str)
        else:
            print("Empty list: ", attachment_str)

    return attachment_id, changes_list


def update_change_fields(changes):
    """ Updates the 'integrated into """

    jira_query = Jira_Query()
    for change in changes:
        integrated_into_all = []
        subject = change.subject

        # Check for integrated into
        if TICKET_PATTERN.match(subject):
            for ticket in get_ticket_list(subject):
                ticket_info = jira_query.get_ticket_info(ticket)
                ticket_project, ticket_number = ticket.split('-')
                with jira_ticket() as my_jira:
                    my_jira.set_project(ticket_project)
                    my_jira.set_number(ticket_number)
                    my_jira = readTicket(my_jira, ticket_info, jira_query)
                    integrated_into_partial = my_jira.get_free_string_c()
                    if integrated_into_partial:
                        for integrated in integrated_into_partial:
                            if integrated not in integrated_into_all:
                                integrated_into_all.append(integrated)

                # Danger! we depend on the last iterable object found
                change.ticket_id = ticket
        else:
            change.ticket_id = 'Unknown'

        # If something was updated
        change.base = '<br />'.join(integrated_into_all) if integrated_into_all else 'TBD'

        # We can do pretty interesting things here, like querying Confluence to auto-format
        # plugins inclusion in our page. Let's say JIRA tickets, labels, graphs, etc.
        change.server_id = jira_server_id

        # Backwards compatibility
        change.branch = change.branch if change.branch else ''


def add_change_to_list(attachment_list, change: ChangeMerged, key='patchset_revision'):
    """ Appends a change to the list if the value for change_number is not already present

    @param attachment_list: list of changes
    @param change: change to be inserted
    @param key: condition to check
    @return: The same attachment_list
    """
    # Convert change to dic
    entry = change.__dict__
    if all(ac.get(key) != entry.get(key) for ac in attachment_list):
        attachment_list.append(entry)
    else:
        print('Skip duplicated:', change)

    return attachment_list


def record_mongo_entry(handler, change_list):
    """

    :param handler: Mongo Connection pointing to a collection
    :param change_list: List of dictionaries representing changes merged
    :return: None
    """
    header("Uploading mongo data")
    collection = handler
    for change in change_list:
        # We're in a transition state, when all records have a patchset_revisions we can remove this
        # section as the unique identifier.
        value = None
        keys = ['change_number', 'patchset_revision']
        for key in takewhile(lambda k: getattr(change, k), keys):
            value = getattr(change, key)

        if not (value and key):
            raise BaseException("Unable to insert unknown value for: {}".format(change))

        print('Inserting [{}]: {}'.format(key, value))
        # upsert (optional): If True, perform an insert if no documents match the filter.
        change_dict = change.__dict__
        collection.find_one_and_replace({key: value}, change_dict, upsert=True)


def write_confluence(page_name, change_merged, parent_name, mongo_collection=None):
    """ Updates the current page contents and adds a new table entry of change_merged is provided

    :param page_name: String for the Title in the page
    :param change_merged: New entry for the change
    :param parent_name: Attach the page_name to this page
    :param mongo_collection: MongoClient connected to a collection
    :return: None
    """
    # Document related
    query = Confluence_Query()

    header2(page_name)
    page_id, version_number, confluence_content = create_page(query, page_name, parent_name)

    # Attachments
    attachments = create_attachment(query, page_id)
    attachment_id, change_list = get_attachment_contents(query, attachments)

    # Append the new contents
    if change_merged:

        # Remove duplicates
        change_list = add_change_to_list(change_list, change_merged)

    # Update fields
    change_list = [ChangeMerged(change) for change in change_list]
    sorted_changes = sorted(change_list, key=lambda change: change.date, reverse=True)
    update_change_fields(sorted_changes)

    # Save the merged change
    if mongo_collection is not None:
        record_mongo_entry(mongo_collection, sorted_changes)

    # Generate HTML content
    lines = [ROW_TEMPLATE.format(**c.__dict__) for c in sorted_changes]
    lines_str = LINE_ENDING.join(lines)

    # Final output
    html_content = html_template.format(header=HEADER, rows=lines_str, style=confluence_css_style)

    # As the macro-id are generated every time confluence is queried
    if is_new_content(confluence_content, html_content):
        header('Upload attachment')
        upload_attachment(query, page_id, attachment_id, change_list)

        header('Upload new content')
        query.update_page(page_id, page_name, html_content, version_number + 1)
    else:
        print('No changes identified during this execution')
