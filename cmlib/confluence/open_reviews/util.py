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
# * Filename: open_reviews/util.py
# *
# * Description:  Holds utilities for open_reviews
# *
# *****************************************************************************
"""
from datetime import datetime

from cmlib.gerrit.review import ChangeInfo

# The goal is to achieve shorter periods. For now this 10 days represent an improvement over the
# initial 14 days.
EXPIRED_BY_DAYS = 10


def get_owner(review, cache, handler):
    """ Return the cached value for and owner of a review

    :param review:  Review object holding the owner entries
    :param cache: Dictionary holding the already queried values for owners
    :param handler: GerritCommit instance
    """
    # Check if already cached
    account_id = review.owner.account_id

    if account_id not in cache:
        cache[account_id] = handler.get_account(account_id)

    return cache.get(account_id)


def is_change_expired(review: ChangeInfo):
    """ Check if change as labels associated to it and if days have passed

    @param review: Gerrit Review to access the last_updated info
    """
    is_expired = False
    verified = review.labels['Verified']
    if verified.get('approved', None):
        last_updated = review.last_updated_datetime
        days_passed = (datetime.now() - last_updated).days
        is_expired = days_passed >= EXPIRED_BY_DAYS

    return is_expired
