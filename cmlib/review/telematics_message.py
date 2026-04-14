#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2021 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename: telematics_review.py
# *
# * Description: Holds the abstraction for having a review assessment
# *
# *****************************************************************************
"""
from cmlib.object import TelematicsObject
from cmlib.review.util import HEADLINE


class ReviewerMessage(TelematicsObject):
    """ Holds the message verdict for a review """

    def __init__(self):
        self._messages = [
            '{head}'.format(head=HEADLINE)
        ]

    def push(self, message):
        """ Push a message to the queue """
        if not isinstance(message, str):
            raise TypeError('Only Strings are allowed')

        self._messages.append(message)

    def __str__(self):
        """ Representation for the message queue """
        return ' \n\n'.join(message for message in self._messages)
