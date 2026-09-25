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
# * Filename:    confluence_build_schedule_tracker.py
# *
# * Description:    Tracks changes in Confluence by a Gerrit hook
# *
# ******************************************************************************
"""
import re
import sys

from cmlib.confluence.util import write_confluence, filter_jenkins_jobs
from cmlib.confluence.weekly_triggers import PAGE_TEMPLATE, NOTICE
from cmlib.confluence.weekly_triggers.periodicity import JobPeriodicity, PeriodicityTable
from cmlib.jenkins.job_config import JenkinsJobConfig
from cmlib.util import util
from cmlib.util.util import confluence_css_style as css_style
from cmlib.jenkins.query import JenkinsAPI

MODES = {
    'weekly': ('Weekly Triggers', re.compile(r'^.*WEEKLY$'), True),
    'daily': ('Build Triggers', re.compile(r'^HTP-.*-BUILD$'), False),
    'oss': ('OSS Triggers', re.compile(r'^HTP-OSS-.*$'), False),
}


def main():
    """ Entry point """
    mode = sys.argv[1]

    title, pattern, include_disabled = MODES.get(mode)

    # Query for Jenkins Jobs
    jenkins_query = JenkinsAPI()
    trigger_jobs = filter_jenkins_jobs(jenkins_query, [], pattern, include_disabled)

    # Get every job periodicity and record it in a dic()
    job_periodicity = []
    for job_name in trigger_jobs:
        with JenkinsJobConfig(job_name, jenkins_query) as job_config:
            last_successful = job_config.get_build_description()

            # Record the results on CRON format
            job_periodicity.append(JobPeriodicity({
                'job_url': job_config.full_url,
                'release_id': job_config.get_release_id(),
                'periodicity': job_config.get_periodicity(),
                'last_baseline': last_successful,
                'trigger': job_config.get_build_trigger(),
                'last_executed': job_config.get_baseline_timestamp(last_successful),
                'color': job_config.color,
            }))
    #
    # Confluence connection
    #
    util.header2('Writing to confluence')
    # From one attribute get all the keys
    if job_periodicity:

        table = PeriodicityTable(job_periodicity)
        headers = table.get_headers()
        rows = table.get_rows()

        # Generate queries
        page_content = dict(notice=NOTICE, style=css_style, th_rows=headers, td_rows=rows)
        html_content = PAGE_TEMPLATE.format(**page_content)

        # Upload the content
        write_confluence(title, html_content, parent_page="Triggers")
    else:
        print("No jobs have been identified")


if __name__ == '__main__':
    main()
