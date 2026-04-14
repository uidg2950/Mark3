#!/usr/bin/python
"""
# ******************************************************************************
# *
# *   (c) 2017-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:    gerrit/query.py
# *
# *   Description: This file contains the class that extends GerritCommand
# *                for accessing changes and accounts information
# *
# ****************************************************************************
"""
from cmlib.gerrit.command import GerritCommand

EXPIRED_AGE = "30d"  # time considered for a review to be "overtime"


def fetch_reviews(status, project, branch, start=0, aged=None):
    """

    @param status:
    @param project:
    @param branch:
    @param start:
    @param aged:
    @return:
    """
    if aged:
        age = "age:{}".format(aged)
    else:
        age = None
    query = project
    params = []
    if status:
        params.append(status)
    if branch:
        params.append(branch)
    if age:
        params.append(age)

    flag = ['start={}'.format(start)]
    additional_fields = ['DETAILED_ACCOUNTS']
    command = GerritCommand()
    all_reviews_info = command.query_changes(query=query, flags=additional_fields, amp_flags=flag, params=params, quote=False)

    return all_reviews_info


def fetch_revs_by_text(text, start=0):
    """

    @param text:
    @param start:
    @return:
    """
    query = "message:{}".format(text)
    params = ['status:merged']
    if start != 0:
        flag = ['start={}'.format(start)]
    else:
        flag = []
    command = GerritCommand()
    all_reviews_info = command.query_changes(query=query, amp_flags=flag, \
                                             params=params)
    return all_reviews_info


def fetch_merged_revs_by_ticket(ticket, start=0):
    """

    @param ticket:
    @param start:
    @return:
    """
    query = "{}".format(ticket)
    params = ['status:merged']
    if start != 0:
        flag = ['start={}'.format(start)]
    else:
        flag = []
    command = GerritCommand()
    all_reviews_info = command.query_changes(query=query, amp_flags=flag, params=params)
    return all_reviews_info
