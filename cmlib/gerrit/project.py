#!/usr/bin/python
# *****************************************************************************
# *
# *  (c) 2016 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *****************************************************************************
from cmlib.gerrit.response import GerritResponse


class ProjectInfo(GerritResponse):
    '''

    '''

    def __init__(self, attrs):
        '''

        :param attrs:
        :return:
        '''
        self.id = None
        self.name = None
        self.parent = None
        self.description = None
        self.state = None
        self.branches = None

        for key, value in attrs.items():
            setattr(self, key, value)