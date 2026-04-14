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
# * Filename:     confluence_continuous_integration_forecast_ratio.py
# *
# * Description: Graphs the comparison by calendar week between merged vs created
# *
# *****************************************************************************
"""
from datetime import datetime
from functools import reduce

from cmlib.confluence.change_merged.util import get_weeks_in_year, get_week_range
from cmlib.confluence.forecast import HTML_CONTENT
from cmlib.confluence.forecast.util import get_page_parameters, retrieve_data_documents, Axes
from cmlib.confluence.forecast.util import plot_me_multiple_bar
from cmlib.confluence.util import write_confluence_with_image


def confluence_me(year, data, page_name, parent_page, axes_labels=None):
    """ Crate plot and submit it to Confluence

    @param year:
    @param data:
    @param page_name:
    @param parent_page:
    @param axes_labels: Labels for the axis in a namedtuple
    @return:
    """
    plot_title = 'Triggered events - {}'.format(year)
    plot_png_file = plot_me_multiple_bar(data, plot_title, axes_labels)
    html_content = HTML_CONTENT.format(title=plot_title, label=plot_png_file)
    write_confluence_with_image(page_name, html_content, parent_page, plot_png_file)


def main():
    """ Entry Point """
    collections = ['created_changes', 'merged_changes']

    # Calculate the date ranges to be used
    # Use get_week_range instead of the direct iso_day to maintain consistency between OS and Locale
    iso_today = datetime.today().isocalendar()

    data = dict()
    for change_type in collections:
        data.update({change_type: dict()})
        parent_page, page_name, year_start, _ = get_page_parameters(change_type, iso_today)
        page_name += " (Ratio)"  # To differentiate with the parallelisms one
        # expand [iso_today[0] in case you wan to cover more than a year
        iso_weeks = reduce(lambda l, x: l + x, [get_weeks_in_year(year) for year in [iso_today[0]]])

        # Connections to retrieve date from systems
        for iso_week in filter(lambda week: week[1] <= iso_today[1], iso_weeks):
            week_start, week_end = get_week_range(iso_week)
            calendar_week = iso_week[1]
            executions = retrieve_data_documents(change_type, week_start, week_end)
            data[change_type].update({calendar_week: len(executions[change_type])})

    # Generate plot and save the document
    axes_labels = Axes(xlabel='Calendar Week', ylabel='Executions')
    confluence_me(year_start.year, data, page_name, parent_page, axes_labels)


if __name__ == '__main__':  # pragma: no cover
    main()
