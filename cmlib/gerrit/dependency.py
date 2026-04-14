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
# *   Filename: dependency.py
# *
# *   Revision History: Holds the information for a dependency
# *
# *****************************************************************************
"""
from cmlib.object import TelematicsObject


class Dependency(TelematicsObject):
    """ Subset of a Review only containing the attributes required to download a dependency """

    def __init__(self, project, branch, refspec, download='cherry-pick'):
        """

        :param project:
        :param branch:
        :param refspec:
        :param download:
        """

        # Order is crucial here, do not modify these declarations
        self.project = project
        self.branch = branch
        self.ref = refspec
        self.download = download

    def __lt__(self, other):
        return self.change_number < other.change_number

    def __le__(self, other):
        return self.change_number <= other.change_number

    def __eq__(self, other):
        return self.ref == other.ref

    def __ne__(self, other):
        return self.ref != other.ref

    def __gt__(self, other):
        return self.change_number > other.change_number

    def __ge__(self, other):
        return self.change_number >= other.change_number

    def __hash__(self):
        """ Return hash(self). """
        # ref: id/patchset
        return hash(self.ref)

    @property
    def change_number(self):
        """ The ref is always compromised by change_number/revision

        :return:
        """
        return int(self.ref.split('/')[0])
