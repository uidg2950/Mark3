#!/usr/bin/python
# ******************************************************************************
# *
# *   (c) 2013-2015 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:     kpi.py
# *
# *   Description:  This file provides the basic class definition for kpi
# *
# *   Revision History:
# *
# *   CQ#    Author           Date          Description of Change(s)
# *   -----  -------------    ----------    ------------------------------------------
# *         A. Quintero       05/07/2015    init version
# ******************************************************************************
from cmlib.util import sanitize


class kpi:
    """
    """

    def __init__(self, name: str, description: str, actual: int, comments: str, target: int=0):
        self.name = name
        self.description = description
        self.target = target
        self.actual = actual if actual > -1 else "NA"
        if not comments:
            comments = 'Explanation of the result, if applicable'
        self.comments = comments

    def __str__(self):
        s = "name:{} target:{} actual:{} comments:{}"
        return s.format(self.name, self.target, self.actual, self.comments)


class kpi_sccd(kpi):
    """

    """

    def __init__(self, actual: int, comments: str, description=None):
        name = 'SCCD'
        if description:
            description = 'Static Code Check Deviations: {}'.format(description)
        else:
            description = 'Static Code Check Deviations'
        comments = sanitize.sanitizeString(comments)
        super(kpi_sccd, self).__init__(name, description, actual, comments)