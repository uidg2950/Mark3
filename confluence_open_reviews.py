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
# * Filename:    confluence_open_reviews.py
# *
# * Description: This script runs 3 sections
# *
# * 1) Calculate the packages monitored by CI or a list of Jenkins jobs
# * 2) Query Gerrit all packages calculated at 1) and store them into a dictionary
# * 3) Publish to Confluence
# ******************************************************************************
"""
import html
import statistics
import sys
import urllib
from datetime import datetime

import pandas
from matplotlib import pyplot as plot

from cmlib.confluence.open_reviews.util import get_owner, is_change_expired, EXPIRED_BY_DAYS
from cmlib.confluence.open_reviews import HTML_TABLE_TEMPLATE, HEADER, ROW
from cmlib.confluence.util import write_confluence_with_image
from cmlib.gerrit.command import GerritCommand
from cmlib.jenkins import jenkins_ci_jobs_blacklist, jenkins_ci_job_pattern
from cmlib.gerrit.review import ReviewInput
from cmlib.jenkins.job_config import JenkinsJobConfig
from cmlib.jenkins.query import JenkinsAPI
from cmlib.review.util import HEADLINE
from cmlib.util import util
from cmlib.util.git import revision_allows_changes
from cmlib.util.util import confluence_css_style, NO_SCORE, GERRIT_MANUAL_TRIGGER


def generate_plot(passed_days):
    """ Based on a list of days generate how many days have passed """

    png = 'open_reviews.png'
    count = len(passed_days)
    mean = statistics.mean(passed_days)
    median = statistics.median(passed_days)
    stdev = statistics.stdev(passed_days, mean)
    data_frame = pandas.DataFrame.from_dict({'days': passed_days})

    # plot and save
    days_in_a_week = 7
    max_passed_days = max(passed_days)
    bins = max_passed_days // days_in_a_week
    title_template = "Stats (mean: {:.0f} / median: {} / stdev: {:.0f} / count: {} / max: {})"
    title = title_template.format(mean, median, stdev, count, max_passed_days)
    data_frame.plot.hist(bins=bins if bins else days_in_a_week, title=title)
    plot.savefig(png)

    return png


def main():
    """ Entry Point """
    is_sysint = len(sys.argv) > 2

    enabled_releases = []
    jenkins_job_definition = dict()  # Holds the job configuration
    jenkins_job_projects = dict()
    gerrit_command = GerritCommand()
    gerrit_url = util.gerrit_url
    accounts_cache = dict()
    open_changes_dict = dict()
    review_status = 'NEW'   # This discriminates the DRAFTS
    queries = dict()  # Queries are repeated, avoid asking the server twice
    # Statistics
    now = datetime.now()
    passed_days = []
    aged_changes = []

    # Resetting reviews
    expired_message = """{head}


    The review has been sitting for more than {} days, resetting Verified score.


    You can re-trigger a new verification at: {}
    """
    expired_message = expired_message.format(EXPIRED_BY_DAYS, GERRIT_MANUAL_TRIGGER, head=HEADLINE)
    review_input = ReviewInput(expired_message, {"Verified": NO_SCORE})

    # Main execution
    util.header('Get Jenkins Jobs projects')
    jenkins_query = JenkinsAPI()
    if is_sysint:
        jenkins_ci_jobs = ['HTP_TELEMATICS_INTEGRATION_REVIEWS']
    else:
        jenkins_ci_jobs = []
        for name, _ in jenkins_query.job_map.items():
            if jenkins_ci_job_pattern.match(name) and name not in jenkins_ci_jobs_blacklist:
                jenkins_ci_jobs.append(name)

    for job_name in jenkins_ci_jobs:
        util.header3(job_name)
        try:
            with JenkinsJobConfig(job_name, jenkins_query) as job_config:
                release_id = job_config.get_release_id()
                job_gerrit_projects = job_config.get_gerrit_projects()

                # Initialize helper dictionaries for configurations
                jenkins_job_definition.update({release_id: job_config})

                # Initialize helper dictionaries
                jenkins_job_projects.update({release_id: job_gerrit_projects})
                enabled_releases.append(release_id)
        except FileNotFoundError:
            util.warning('Job {} cannot be found'.format(job_name))

    util.header("Processing info")
    for release_id, job_config in jenkins_job_projects.items():
        util.header2(release_id)
        open_changes_dict.update({release_id: {}})

        for project_key, branch in job_config.projects.items():

            # Log the entry
            open_changes_dict[release_id].update({project_key: {}})

            # Query based on status + project
            review_status_query = 'status:{}'.format(review_status)
            project_name_query = 'project:{}'.format(project_key)
            query = ' '.join([review_status_query, project_name_query])

            # Check if the query is already cached
            if query not in queries:
                related_changes = gerrit_command.query_changes(query=query)
                queries.update({query: related_changes})
            related_changes = queries.get(query)

            for revision in filter(revision_allows_changes, branch.revisions):
                changes_per_branch = [c for c in related_changes if c.branch == revision]
                open_changes_dict[release_id][project_key].update({revision: changes_per_branch})

    util.header('Checking for open reviews')
    lines = ""
    for release_id, projects in sorted(open_changes_dict.items()):
        for project, branches in projects.items():
            for branch, reviews in sorted(branches.items()):
                for review in sorted(reviews, key=lambda x: x.owner.account_id):
                    subject = review.subject
                    url = review.number
                    owner = get_owner(review, accounts_cache, gerrit_command)

                    # If the review has been open for too long remove the verified
                    change_id = review.change_id
                    try:
                        review_detail = gerrit_command.get_change(change_id, project, branch, True)
                    except urllib.error.HTTPError:
                        continue

                    days_since_update = (now - review.last_updated_datetime).days
                    if is_change_expired(review_detail):
                        aged_changes.append(review_detail)
                        gerrit_command.set_review(change_id, project, branch, 'current', review_input)

                    # Prepare the output
                    my_args = {
                        'release': release_id,
                        'project': project,
                        'branch': branch,
                        'subject': html.escape(subject),
                        'url': url,
                        'number': url,
                        'owner': owner.name,
                        'gerrit_url': gerrit_url,
                        'last_update': review_detail.last_updated,
                        'days_since_update': days_since_update
                    }
                    lines += ROW.format(**my_args)

                    # Record average dates
                    passed_days.append(days_since_update)
                # End reviews
            # End branches
        # End projects
    # End open changes

    util.header2('Summary')
    print("aged_changes: ", len(aged_changes))
    for aged_change in aged_changes:
        print(aged_change)

    util.header2('Generate plot')
    graph = generate_plot(passed_days)

    util.header2('Writing to confluence')
    page_name = 'Open Reviews SysInt' if is_sysint else 'Open Reviews'
    html_content = HTML_TABLE_TEMPLATE.format(header=HEADER, rows=lines, style=confluence_css_style, filename=graph)
    write_confluence_with_image(page_name, html_content, image_name=graph)


if __name__ == '__main__':
    main()
