#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2021 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     confluence_continuous_integration_hindsight.py
# *
# * Description: Graphs the parallelism 'dimmer' data in confluence
# *
# *****************************************************************************
"""
from collections import Counter
from datetime import datetime, timedelta
from urllib.parse import urlparse

from cmlib.confluence.forecast import HTML_CONTENT
from cmlib.confluence.forecast.util import Axes
from cmlib.confluence.forecast.util import retrieve_data_documents, calculate_execution_date_range
from cmlib.confluence.forecast.util import plot_me, plot_me_multiple_bar, plot_me_horizontal_bar
from cmlib.confluence.util import write_confluence_with_image


def confluence_me(executions, data, page_name, plot, axes_labels=None):
    """ Create plot and submit it to Confluence

    @param executions:
    @param data:
    @param page_name:
    @param plot: Plot callback for simple or multiple plots
    @param axes_labels: Labels for the axis in a namedtuple
    @return:
    """
    kwargs = dict()

    # Generate local image
    if plot is not plot_me_multiple_bar:
        kwargs.update({'change_type': 'pass'})

    # Add labels if present
    if axes_labels:
        kwargs.update({'axes_labels': axes_labels})

    first_occurrence, last_occurrence = calculate_execution_date_range(executions)
    title = '({} - {})'.format(first_occurrence, last_occurrence)
    plot_png_file = plot(data, title, **kwargs)

    # Publish results - Confluence pages are case-sensitive hence all of these operations
    parent_page = ' '.join(page_name.split()[0:2]).lower().capitalize()
    html_content = HTML_CONTENT.format(title=title, label=plot_png_file)
    write_confluence_with_image(page_name, html_content, parent_page, plot_png_file)


def plot_accumulated_iso_week(counter: Counter, executions, page_name):
    """ Generate based on history

    @param counter:
    @param executions:
    @param page_name:
    @return:
    """
    data = dict()
    axes_labels = Axes(xlabel='Calendar Week', ylabel='Executions')
    for iso_week, count in dict(counter).items():
        year, week, _ = iso_week
        if year not in data:
            data.update({year: dict()})
        data[year].update({week: data[year].get(week, 0) + count})
    confluence_me(executions, data, page_name, plot_me_multiple_bar, axes_labels)


def plot_accumulated_iso_categories(counter, executions, page_name):
    """ Generate based on categories """
    categories = ['year', 'cw', 'weekday']

    for index, category in enumerate(categories):
        data = dict()
        xlabel = category.capitalize()
        axes_labels = Axes(xlabel=xlabel, ylabel='Executions')
        for iso_week, count in dict(counter).items():
            entry = iso_week[index]
            data.update({entry: data.get(entry, 0) + count})

        page_name_c = page_name + " ({})".format(category)
        confluence_me(executions, data, page_name_c, plot_me, axes_labels)


def plot_accumulated_hourly(counter, executions, page_name):
    """ Generate based on categories """
    data = dict()
    page_name_c = page_name + " (hour)"
    axes_labels = Axes(xlabel='Hour', ylabel='Executions')

    for hour, count in dict(counter).items():
        data.update({hour: data.get(hour, 0) + count})

    confluence_me(executions, data, page_name_c, plot_me, axes_labels)


def plot_accumulated_project(counter, executions, page_name):
    """ Generate based on categories """
    data = dict()
    page_name_c = page_name + " (project)"
    axes_labels = Axes(xlabel='Executions', ylabel='Project')

    for project, count in dict(counter).items():
        data.update({project: data.get(project, 0) + count})

    confluence_me(executions, data, page_name_c, plot_me_horizontal_bar, axes_labels)


def plot_accumulated_url(counter, executions, page_name):
    """ Generate based on categories """
    data = dict()
    page_name_c = page_name + " (server)"
    axes_labels = Axes(xlabel='Server', ylabel='Executions')

    for server, count in dict(counter).items():
        data.update({server: data.get(server, 0) + count})

    confluence_me(executions, data, page_name_c, plot_me, axes_labels)


def main():
    """ Entry Point """
    today = datetime.today()
    projection = dict(_id=False, date=True, project=True, change_url=True)

    for change_type in ['created_changes', 'merged_changes']:
        # Determine the page name by capitalizing all the words
        page_name = ' '.join(c.capitalize() for c in change_type.split('_')) + ' Accumulated'

        # Connections to retrieve date from systems
        year_start = today - timedelta(days=365 * 2)

        # Get all executions and convert group them by counters
        executions = retrieve_data_documents(change_type, year_start, today, projection)
        iso_counter = Counter([e['date'].isocalendar() for e in executions[change_type]])
        hourly_counter = Counter(e['date'].hour for e in executions[change_type])
        project_counter = Counter(e['project'] for e in executions[change_type])
        url_counter = Counter(urlparse(e['change_url']).hostname for e in executions[change_type])

        # Generate based on history
        plot_accumulated_iso_week(iso_counter, executions[change_type], page_name)

        # Generate based on categories
        plot_accumulated_iso_categories(iso_counter, executions[change_type], page_name)

        # Plot by local time hours
        plot_accumulated_hourly(hourly_counter, executions[change_type], page_name)

        # Plot by package hits
        plot_accumulated_project(project_counter, executions[change_type], page_name)

        # Plot by server hits
        plot_accumulated_url(url_counter, executions[change_type], page_name)


if __name__ == '__main__':  # pragma: no cover
    main()
