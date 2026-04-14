#!/usr/bin/python
"""
# ******************************************************************************
# *
# * (c) 2020 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:    children_map.py
# *
# * Description: Utilites for change_merged page generation
# *
# ******************************************************************************
"""
from cmlib.confluence.generic import Generic


class ChildrenMap(Generic):
    """ Returns a JSON map representing multiple ordered collections of content children """
    def __init__(self, attrs):
        self.page = None
        self._links = None
        self._expandable = None
        Generic.__init__(self, attrs)
