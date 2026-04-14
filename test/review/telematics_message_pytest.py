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
# * Filename:     telematics_message_pytest.py
# *
# * Description:    Unit Test for functions contained at cmlib.review.telematics_review
# *
# *****************************************************************************
"""
import unittest
from unittest import TestCase

from cmlib.review.telematics_message import ReviewerMessage


class ReviewerMessageTestCase(TestCase):

    """ Test for functions associated to ReviewerMessage """

    def test_reviewer_message(self):
        """ Test default instance """
        reviewer_message = ReviewerMessage()

        # Verify the object was created
        self.assertIsNotNone(reviewer_message)

    def test_reviewer_message_push(self):
        """ Test default instance and push a message """
        reviewer_message = ReviewerMessage()
        reviewer_message.push('Hello World')

        self.assertIsInstance(str(reviewer_message), str)

    def test_reviewer_message_push_exception(self):
        """ Test default instance and push a message in a bad format """
        reviewer_message = ReviewerMessage()

        for value in [1, 0.1, False, {}]:
            with self.subTest(type(value)):
                with self.assertRaises(TypeError):
                    reviewer_message.push(value)


if __name__ == '__main__':  # pragma: no cover
    unittest.main()
