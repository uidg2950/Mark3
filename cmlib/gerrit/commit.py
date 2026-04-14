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
class CommitInfo:
    """

    """
    def __init__(self, attrs):
        """

        :param attrs:
        """
        self.commit = None
        self.parents = None
        self.author = None
        self.subject = None

        for key, value in attrs.items():
            setattr(self, key, value)
