#!/usr/bin/python
# *****************************************************************************
# *
# *  (c) 2016 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:
# *
# *   Revision History:
# *
# *****************************************************************************
class Author:
    '''

    '''
    def __init__(self, attrs):
        '''

        :param attrs:
        '''
        self.email = None
        self.name = None
        self.username = None
        self._account_id = None

        for key, value in attrs.items():
            setattr(self, key, value)

    @property
    def account_id(self):
        """

        :return:
        """
        return self._account_id

    @account_id.setter
    def account_id(self, value):
        """

        :param self:
        :param value:
        :return:
        """
        self._account_id = value

class GitPersonInfo:

    def __init__(self, attrs):
        """
        """
        self.name = None
        self.email = None
        self.date = None
        self.tz = None

        for key, value in attrs.items():
            setattr(self, key, value)