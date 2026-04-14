#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2020-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     review/util.py
# *
# * Description:
# *     Helper utilities to manage and handle code reviews.
# *
# *****************************************************************************
"""
import re
from urllib.parse import urljoin

from cmlib.django.revisions import Project
from cmlib.gerrit.labels import LabelVerified
from cmlib.jenkins.query import JenkinsAPI
from cmlib.util.util import COMMIT_HASH_PATTERN

HEADLINE = 'Automated ticket status review'


def get_score(delta, test_verdict, code_type, languages):
    """Calculates if the change is suitable to be merged based on a delta value

    :param delta: difference between the previous and current score
    :param test_verdict: passed, failed or none
    :param code_type: dictionary key for getting the resolution function
    :param languages: dictionary information to retrieve functions
    :return:
    """

    # Depending on the analysis tools used the delta could be positive or negative
    # For positive cases we look for the quality score to get increased
    # For non-positive cases we look for the count of issues remain the same or decrease
    if 'score' in languages[code_type] and languages[code_type]['score'] == 'positive':
        score = LabelVerified.FAILS if delta < 0 else LabelVerified.VERIFIED
        if test_verdict and (test_verdict != 'pass'):
            score = LabelVerified.FAILS
    else:
        score = LabelVerified.FAILS if delta > 0 else LabelVerified.VERIFIED

    return score


def parse_build_flags(flags_list):
    """ Based on a list of modifiers return the translated relevant values

    Supported modifiers are: clobber, skip-clobber and key=value pairs
    :params flags_list: list of build modifiers
    """
    return_value = set()
    for build_flag in flags_list:
        if build_flag.lower() == 'clobber':
            return_value.add('BUILD_CLOBBER=true')
        elif build_flag.lower() == 'skip-clobber':
            return_value.add('BUILD_CLOBBER=skip')
        elif re.match(r'\w+=[^\s]+', build_flag):
            # The modifiers also trigger a clobber in the case the tooling is changed
            return_value.add('BUILD_CLOBBER=true')

            # All modifier are passed as-is
            return_value.add(build_flag)

    return return_value


def check_shebang(shebang, filename, languages):
    """ Adds a filename into 'languages' if the shebang matches its extension pattern

    :param shebang: first line of a file
    :param filename: new file to be appended to the record
    :param languages: dictionary information to retrieve functions
    :return:
    """
    for language in languages:
        shebang_pattern = languages[language]['shebang']
        if shebang and shebang_pattern.match(shebang):
            languages[language]['files'].append(filename)


def get_final_verdict(message, resolution, verdict, build_log, log_type):
    """ Add final information to the review """
    message += ' \n\n * Summary: {}'.format(resolution)
    message += ' \n\n\n * SysInt verdict: {}'.format(verdict)
    message += ' \n\n * Build Log: {}{type}'.format(build_log, type=log_type)

    with JenkinsAPI(initialize=False) as jenkins_query:
        # SCDC: Static Code Deviation Check
        # cobertura: Code Coverage
        for url in ['scdc', 'cobertura']:
            tested_url = urljoin(build_log, url)
            if jenkins_query.get_file(tested_url):
                message += ' \n\n * {0} Log: {1}'.format(url.capitalize(), tested_url)

    return message


def remove_unused_lines(project: Project):
    """ Based on our rules discard not applicable lines

    @param project: Project instance
    @return:
    """
    return_value = None

    if not COMMIT_HASH_PATTERN.match(project.revision) and project.releases:
        return_value = project

    return return_value
