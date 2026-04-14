#!/usr/bin/python
"""
# *****************************************************************************
# *
# *  (c) 2016-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *****************************************************************************
"""
from cmlib.object import TelematicsObject


class RelatedChangeAndCommitInfo:
    """

    """
    def __init__(self, attrs):
        self.change_id = None
        self.commit = None
        self._change_number = None
        self._revision_number = None
        self._current_revision_number = None
        self.status = None

        for key, value in attrs.items():
            setattr(self, key, value)


class RelatedChangesInfo(TelematicsObject):
    """ Holds the Representation for RelatedChangesInfo """

    def __init__(self, attrs):
        """ Constructor """
        self.changes = []
        for key, value in attrs.items():
            setattr(self, key, value)