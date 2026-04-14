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
# * Filename:     gerrit/labels.py
# *
# * Description:  Holds Enumerations for Values permitted as labels
# *
# *****************************************************************************
"""
from enum import unique, Enum


@unique
class LabelVerified(Enum):
    """ Holds the known states of label verified """
    FAILS = '-1'
    NO_SCORE = '0'
    VERIFIED = '1'
