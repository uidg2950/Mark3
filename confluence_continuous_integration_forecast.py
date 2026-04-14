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
# * Filename:     confluence_continuous_integration_forecast.py
# *
# * Description: Graphs the parallelism 'dimmer' data in confluence
# *
# *****************************************************************************
"""
from datetime import datetime

from cmlib.confluence.forecast import HTML_CONTENT
from cmlib.confluence.forecast.util import retrieve_data_documents, retrieve_applicable_releases, \
    calculate_execution_date_range
from cmlib.confluence.forecast.util import get_page_parameters, expected_executions, plot_me
from cmlib.confluence.util import write_confluence_with_image


def confluence_me(executions, change_type, data, page_name, parent_page):
    """ Create plot and submit it to Confluence

    @param executions:
    @param change_type:
    @param data:
    @param page_name:
    @param parent_page:
    @return:
    """
    first_occurrence, last_occurrence = calculate_execution_date_range(executions[change_type])
    title = 'Job executions parallelized ({} - {})'.format(first_occurrence, last_occurrence)
    plot_png_file = plot_me(data, title, change_type)
    html_content = HTML_CONTENT.format(title=title, label=plot_png_file)
    write_confluence_with_image(page_name, html_content, parent_page, plot_png_file)


def main():
    """ Entry Point """
    # Calculate the date ranges to be used
    # Use get_week_range instead of the direct iso_day to maintain consistency between OS and Locale
    iso_day = datetime.today().isocalendar()

    data = dict()
    for change_type in ['created_changes']:
        parent_page, page_name, year_start, year_end = get_page_parameters(change_type, iso_day)
        # Connections to retrieve date from systems
        executions = retrieve_data_documents(change_type, year_start, year_end)
        releases, applicable = retrieve_applicable_releases()

        for index, _ in enumerate(releases):
            parallelism = index + 1
            # We need to calculate the number of jobs it could have implied
            expected = expected_executions(parallelism, executions[change_type], applicable)
            data.update({parallelism: expected})

        # Generate plot and save the document
        confluence_me(executions, change_type, data, page_name, parent_page)


if __name__ == '__main__':  # pragma: no cover
    main()
