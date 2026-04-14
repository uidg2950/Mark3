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


class GroupInfo(GerritResponse):
    """

    """
    def __init__(self, attrs):
        self.id = None
        self.name = None
        self.url = None
        self.options = None
        self.description = None
        self.group_id = None
        self.owner = None
        self.owner_id = None
        self.members = None
        self.includes = None

        for key, value in attrs.items():
            setattr(self, key, value)