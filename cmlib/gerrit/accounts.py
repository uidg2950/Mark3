#!/usr/bin/python
"""
# *****************************************************************************
# *
# *  (c) 2016-2020 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *****************************************************************************
"""
from cmlib.gerrit.response import GerritResponse


class AccountInfo(GerritResponse):
    """The AccountInfo entity contains information about an account.

    https://gerrit-review.googlesource.com/Documentation/rest-api-accounts.html#account-info
    """
    def __init__(self, attrs=None):
        self._account_id = None
        self.name = None
        self.email = None
        self.secondary_emails = None
        self.username = None
        self._more_accounts = None

        if not attrs:
            attrs = dict()

        for key, value in attrs.items():
            setattr(self, key, value)

    @property
    def account_id(self):
        """ Getter for _account_id """
        return self._account_id

    def __hash__(self):
        """ Return hash(self). """
        return int(self.account_id)

    def __lt__(self, other):
        """ Return self < other """
        return self.account_id < other.account_id

    def __le__(self, other):
        """ Return self <= other """
        return self.account_id <= other.account_id

    def __gt__(self, other):
        """ Return self > other """
        return self.account_id > other.account_id

    def __ge__(self, other):
        """ Return self >= other """
        return self.account_id >= other.account_id

    def __eq__(self, other):
        """ Return self == other """
        return self.account_id == other.account_id

    def __ne__(self, other):
        """ Return self != other """
        return self.account_id != other.account_id


class AccountDetailInfo(AccountInfo):
    """Retrieves the details of an account as an AccountDetailInfo entity.

    https://gerrit-review.googlesource.com/Documentation/rest-api-accounts.html#get-detail
    """

    # This class only ass one attribute and inherits all others from AccountInfo
    # pylint: disable=too-few-public-methods

    def __init__(self, attrs):
        """

        @param attrs: dictionary holding attributes
        """
        self.registered_on = None       # The timestamp of when the account was registered.

        super().__init__(attrs)
