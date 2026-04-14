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
# * Filename: weekly_triggers/util.py
# *
# *
# * Description: Representation of the Jenkins Triggers for CRON
# *
# *****************************************************************************
"""
from urllib.parse import urlsplit

DAYS = {
    '0': 'Sunday', '1': 'Monday', '2': 'Tuesday', '3': 'Wednesday',
    '4': 'Thursday', '5': 'Friday', '6': 'Saturday', '7': 'Sunday',
    'H': 'any', '*': 'any'
}


def get_url_basename(url):
    """ Prints the base name for the job """
    # The urlsplit returns the site with a trailing '/', so we pick the second latest element
    base_name = urlsplit(url).path
    base_name = base_name.split('/')[-2]

    return base_name


def parse_day_of_week(day_of_week):
    """ Based ons a range of days onf the week return its verbose representation

    :param day_of_week: cron format for DOW, either single, multiple or range
    """
    if isinstance(day_of_week, int):
        day_of_week = str(day_of_week)

    if '-' in day_of_week:
        dow_start, dow_end = day_of_week.split('-')
        verbose = DAYS.get(dow_start) + ' to ' + DAYS.get(dow_end)
    elif ',' in day_of_week:
        verbose = ','.join(DAYS.get(d) for d in day_of_week.split(','))
    else:
        verbose = DAYS.get(day_of_week, day_of_week)

    verbose += ', around '

    return verbose


def parse_cron(periodicity):
    """ Our best guest to display parse CRON """
    hours = {'H': 'any', '*': 'any'}
    minutes = {'H': 'any', '*': 'any'}

    if '@' not in periodicity:
        try:
            minute, hour, _, _, dow = periodicity.split()

            # Check for ranges
            verbose = parse_day_of_week(dow)
            verbose += hours.get(hour, hour) + ' hrs '
            verbose += minutes.get(minute, minute) + ' minute(s)'
        except TypeError:
            verbose = 'ERROR'
    else:
        verbose = periodicity.replace('@', '')

    return verbose
