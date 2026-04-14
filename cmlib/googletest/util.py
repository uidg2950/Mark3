#!/usr/bin/python
"""
# **************************************************************************************************
# *
# * (c) 2019 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     util.py
# *
# * Description:
# *     This library contains helper functions to parse and analyse Google Test results
# *
# **************************************************************************************************
"""
import re

from cmlib.googletest import GOOGLE_SUCCESS_RATE


def read_percentage(line):
    """Reads a str line and extracts the first match for a percentage in int format

    :param line:
    :return:
    """

    try:
        percentage = int(re.match(r'(\d+)%.*', line).group(1))
    except IndexError:
        percentage = 0

    return percentage


def get_google_test_pass_rates(new_success_rate=None):
    """Receives a dictionary with the current success rate of any of the
    available keys on GOOGLE_SUCCESS_RATE and updates it's value

    :param new_success_rate:
    """
    success_rates = GOOGLE_SUCCESS_RATE.copy()

    if not new_success_rate:
        return success_rates

    for key, value in new_success_rate.items():
        if key in success_rates:
            success_rates[key] = value

    return success_rates
