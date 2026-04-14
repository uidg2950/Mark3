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
# * Filename:     gerrit/access.py
# *
# * Description:  Holds Classes to Parse Gerrit account data
# *
# *****************************************************************************
"""

from cmlib.gerrit.response import GerritResponse
from cmlib.util.util import warning


class PermissionRuleInfo(GerritResponse):
    """ Contains information about a permission rule that is assigned to group """

    def __init__(self, attrs=None):

        if not attrs:
            attrs = dict()

        self.action = None
        self.force = None
        self.min = None
        self.max = None

        for key, value in attrs.items():
            setattr(self, key, value)


class PermissionInfo(GerritResponse):
    """ Contains information about an assigned permission """

    def __init__(self, attrs):
        self.label = None
        self.exclusive = None
        self.UUIDs = []         # pylint: disable=invalid-name

        for key, value in attrs.items():
            if key == 'rules':
                for rule in value:
                    self.UUIDs.append(rule)
            else:
                setattr(self, key, value)


class AccessSectionInfo(GerritResponse):
    """ Describes the access rights that are assigned on a ref """

    def __init__(self, attrs):
        self.read = None
        self.owner = None

        for key, value in attrs.items():
            if key == 'permissions':
                for key1, value1 in value.items():
                    setattr(self, key1, PermissionInfo(value1))
            else:
                setattr(self, key, value)


class ProjectAccessInfo(GerritResponse):
    """ Contains information about the access rights for a project """

    def __init__(self, attrs=None):
        self.revision = None
        self.inherits_from = None
        self.local = None
        self.is_owner = None
        self.owner_of = None
        self.can_upload = None
        self.can_add = None
        self.config_visible = None

        if not attrs:
            attrs = dict()

        for key, value in attrs.items():
            if key == 'local':
                local = dict()
                if value:
                    # Remove permissions for '/for/' branches, we only care for refs/ or refs/heads
                    local = {k: AccessSectionInfo(v) for k, v in value.items() if '/for/' not in k}
                else:
                    warning('No references available')
                self.local = local
            else:
                setattr(self, key, value)
