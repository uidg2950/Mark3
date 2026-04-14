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
# * Filename:    results.py
# *
# * Description:    Represents a Confluence Results
# *
# ******************************************************************************
"""
from cmlib.confluence.generic import Generic


class Results(Generic):
    """ Represents the output for a CQL search """
    def __init__(self, attrs):
        self.start = None
        self.limit = None
        self.size = None
        self.results = None
        self._links = None

        Generic.__init__(self, attrs)
