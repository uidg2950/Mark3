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
# *   Filename: gerrit/revision.py
# *
# *****************************************************************************
"""
from cmlib.gerrit.parent import Parent
from cmlib.object import TelematicsObject


class Revision(TelematicsObject):
    """ Holds the definition for a Gerrit Revision """

    def __init__(self, attrs):
        """ Constructor """
        self.message = None
        self.subject = None
        self.parents = []

        for key, value in attrs.items():
            if key == 'parents':
                for parent in value:
                    self.parents.append(Parent(parent))
            else:
                setattr(self, key, value)

    @property
    def is_merge_commit(self):
        """ There's no native way to know if a change is a merge rather than having two parents """
        return len(self.parents) > 1
