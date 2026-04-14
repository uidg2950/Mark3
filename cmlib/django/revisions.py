#!/usr/bin/python
"""
# *****************************************************************************
# *
# *  (c) 2021 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename: django/revisions.py
# *
# *****************************************************************************
"""
from cmlib.repo.util import get_branch_priority_map
from cmlib.repo.util import DEFAULT_BRANCH_PRIORITY as DEFAULT_PRIORITY


def from_json(json_object):
    """ Converts a JSON entry into a Python Object

    @param json_object:
    @return:
    """
    if json_object:
        json_object = Project(json_object)

    return json_object


class Project:
    """ Hols the date for the REST entry revisions """

    PRIORITIES = get_branch_priority_map()

    def __init__(self, attrs=None):
        """ Constructor

        @param attrs: dictionary with properties
        """
        if not attrs:
            attrs = dict()

        self.project = None
        self.revision = None
        self.releases = []
        self._priority = 0

        for key, value in attrs.items():
            setattr(self, key, value)

    @property
    def priority(self):
        """ Get the priority as the highest of the ones defines in releases """
        if not self._priority:
            self._priority = min(self.PRIORITIES.get(r, DEFAULT_PRIORITY) for r in self.releases)

        return self._priority

    def __lt__(self, other):
        """ Sort based on the number or releases it applies """
        return self.priority < other.priority

    def __le__(self, other):
        """ Sort based on the number or releases it applies """
        return self.priority <= other.priority

    def __eq__(self, other):
        """ Sort based on the number or releases it applies """
        return self.priority == other.priority

    def __ne__(self, other):
        """ Sort based on the number or releases it applies """
        return self.priority != other.priority

    def __gt__(self, other):
        """ Sort based on the number or releases it applies """
        return self.priority > other.priority

    def __ge__(self, other):
        """ Sort based on the number or releases it applies """
        return self.priority >= other.priority
