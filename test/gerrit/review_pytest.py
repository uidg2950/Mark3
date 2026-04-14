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
# * Filename:     gerrit/review_pytest.py
# *
# * Description: Test Cases for gerrit/review.py
# *
# *****************************************************************************
"""
import json
import unittest
from datetime import datetime

from test.gerrit.accounts_pytest import ACCOUNT_INFO_TEMPLATE

from cmlib.gerrit.labels import LabelVerified
from cmlib.gerrit.accounts import AccountInfo
from cmlib.gerrit.review import ChangeInfo, ReviewResult
from cmlib.gerrit.review import TopicInput, DeleteVoteInput, HashtagsInput, ReviewInput
from cmlib.gerrit.review import ReviewInputEncoder
from cmlib.gerrit.review import ReviewerResult, ReviewerInput, ReviewerInfo
from cmlib.util.util import NO_SCORE, PLUS_ONE


class ChangeInfoTestCase(unittest.TestCase):
    """ Test for functions associated to Review """

    def setUp(self) -> None:
        self.default_values = [None, {}, 'n/a']
        self.attrs = {
            'created': '2021-03-17 23:22:22.000000000',
            'updated': '2021-03-18 17:22:34.000000000',
        }

    def test_change_info_empty(self):
        """ Check for empty instantiation """
        change_info = ChangeInfo()
        for attribute, value in vars(change_info).items():
            # Check that all attributes are None
            with self.subTest(attribute):
                self.assertIn(value, self.default_values)

    def test_change_info(self):
        """ Check for default instantiation """
        attrs = dict()
        change_info = ChangeInfo(attrs)
        for attribute, value in vars(change_info).items():
            # Check that all attributes are None
            with self.subTest(attribute):
                self.assertIn(value, self.default_values)

    def test_change_info_last_updated_datetime(self):
        """ Check for last_updated property """
        change_info = ChangeInfo(self.attrs)

        expected = '03/18/21'  # This reflects the local time
        last_updated = change_info.last_updated
        last_updated_datetime = change_info.last_updated_datetime

        # Check a str and datetime are returned
        self.assertIsInstance(last_updated, str)
        self.assertIsInstance(last_updated_datetime, datetime)

        # Check for the change in format, for now we don't care about the time
        self.assertTrue(last_updated.startswith(expected))


class ReviewResultTestCase(unittest.TestCase):
    """ Test Cases for ReviewResult """

    def setUp(self) -> None:
        """ Default values """
        self.default_values = None

    def test_review_result_empty(self):
        """ Check for empty instantiation """
        review_result = ReviewResult()
        for attribute, value in vars(review_result).items():
            # Check that all attributes are None
            with self.subTest(attribute):
                self.assertEqual(value, self.default_values)

    def test_review_result_default(self):
        """ Check for default instantiation """
        attrs = dict()
        review_result = ReviewResult(attrs)
        for attribute, value in vars(review_result).items():
            # Check that all attributes are None
            with self.subTest(attribute):
                self.assertEqual(value, self.default_values)

    def test_review_result(self):
        """ Check for full instance """
        review_result = ReviewResult({
            'labels': {'Verified': NO_SCORE},
            'reviewers': dict(),
            'ready': True

        })
        for attribute, value in vars(review_result).items():
            # Check that all attributes are None
            with self.subTest(attribute):
                self.assertIsNotNone(value)


class ReviewerResultTestCase(unittest.TestCase):
    """ Test Cases for ReviewerResult """

    def setUp(self) -> None:
        """ Default values """
        self.default_value = {
            'confirm': False    # Only this value has a fixed setting all others expect a None
        }

    def test_reviewer_result_empty(self):
        """ Check for empty instantiation """
        reviewer_result = ReviewerResult()
        for attribute, value in vars(reviewer_result).items():
            # Check that all attributes are None
            with self.subTest(attribute):
                self.assertEqual(value, self.default_value.get(attribute, None))

    def test_reviewer_result_default(self):
        """ Check for default instantiation """
        attrs = dict()
        reviewer_result = ReviewerResult(attrs)
        for attribute, value in vars(reviewer_result).items():
            with self.subTest(attribute):
                self.assertEqual(value, self.default_value.get(attribute, None))

    def test_reviewer_result(self):
        """ Check for full instance """
        reviewer_result = ReviewerResult({
            'input': ReviewerInput(),
            'reviewers': [ReviewerInfo()],
            'ccs': [AccountInfo()],
            'removed': [AccountInfo()],
            'error': 'cause',
            'confirm ': True,
        })
        for attribute, value in vars(reviewer_result).items():
            # Check that all attributes are set
            with self.subTest(attribute):
                self.assertIsNotNone(value)


class ReviewerInfoTestCase(unittest.TestCase):
    """ Test Cases for ReviewerInfo """

    def setUp(self) -> None:
        """ Default values """
        self.default_value = None

    def test_review_result_empty(self):
        """ Check for empty instantiation """
        reviewer_info = ReviewerInfo()
        for attribute, value in vars(reviewer_info).items():
            # Check that all attributes are None
            with self.subTest(attribute):
                self.assertEqual(value, self.default_value)

    def test_reviewer_info_default(self):
        """ Check for default instantiation """
        attrs = dict()
        reviewer_info = ReviewerInfo(attrs)
        for attribute, value in vars(reviewer_info).items():
            with self.subTest(attribute):
                self.assertEqual(value, self.default_value)

    def test_reviewer_info(self):
        """ Check for full instance

        ReviewerInfo has the same fields as AccountInfo and includes detailed account information.
        In addition: approvals
        """
        account_info = ACCOUNT_INFO_TEMPLATE
        account_info['approvals'] = PLUS_ONE

        reviewer_info = ReviewerInfo(account_info)
        for attribute, value in vars(reviewer_info).items():
            # Check that all attributes are set
            with self.subTest(attribute):
                self.assertIsNotNone(value)


class DeleteVoteInputTestCase(unittest.TestCase):
    """ Test Cases for DeleteVoteInput """
    def setUp(self) -> None:
        """ Default values for the Tests """
        self.default_values = None

    def test_delete_vote_input_empty(self):
        """ Check for empty instantiation """
        delete_vote_input = DeleteVoteInput()
        for attribute, value in vars(delete_vote_input).items():
            # Check that all attributes are None
            with self.subTest(attribute):
                self.assertEqual(value, self.default_values)

    def test_delete_vote_input_default(self):
        """ Check for default instantiation """
        attrs = dict()
        delete_vote_input = DeleteVoteInput(attrs)
        for attribute, value in vars(delete_vote_input).items():
            # Check that all attributes are None
            with self.subTest(attribute):
                self.assertEqual(value, self.default_values)

    def test_delete_vote_input(self):
        """ Check for full instance """
        review = DeleteVoteInput(dict(label='TP', notify='NONE', notify_details='to:'))
        for attribute, value in vars(review).items():
            # Check that all attributes are None
            with self.subTest(attribute):
                self.assertIsNotNone(value)


class TopicInputTestCase(unittest.TestCase):
    """ Test Cases for TopicInput """

    def setUp(self) -> None:
        """ Default values for the Tests """
        self.default_values = r''

    def test_topic_input_empty(self):
        """ Check for empty instantiation """
        review = TopicInput()
        for attribute, value in vars(review).items():
            # Check that all attributes are None
            with self.subTest(attribute):
                self.assertIn(value, self.default_values)

    def test_topic_input_default(self):
        """ Check for default instantiation """
        attrs = dict()
        review = TopicInput(attrs)
        for attribute, value in vars(review).items():
            # Check that all attributes are None
            with self.subTest(attribute):
                self.assertIn(value, self.default_values)

    def test_topic_input(self):
        """ Check for full instance """
        review = TopicInput(dict(topic='TP'))
        for attribute, value in vars(review).items():
            # Check that all attributes are None
            with self.subTest(attribute):
                self.assertIsNotNone(value)


class HashtagsInputTestCase(unittest.TestCase):
    """ Test cases for HashtagsInput """

    def setUp(self) -> None:
        """ Default values for the Tests """
        self.default_values = ['']

    def test_hashtag_input_empty(self):
        """ Check for empty instantiation """
        hashtags_input = HashtagsInput()
        for attribute, value in vars(hashtags_input).items():
            # Check that all attributes are None
            with self.subTest(attribute):
                self.assertEqual(value, self.default_values)

    def test_hashtag_input_default(self):
        """ Check for default instantiation """
        attrs = dict()
        hashtags_input = HashtagsInput(attrs)
        for attribute, value in vars(hashtags_input).items():
            # Check that all attributes are None
            with self.subTest(attribute):
                self.assertEqual(value, self.default_values)

    def test_hashtag_input(self):
        """ Check for full instance """
        hashtags_input = HashtagsInput(dict(add=['hashtag1'], remove=['hashtag2']))
        for attribute, value in vars(hashtags_input).items():
            # Check that all attributes are None
            with self.subTest(attribute):
                self.assertIsNotNone(value)

    def test_hashtag_input_exception(self):
        """ Check for an error raised when something that is not list is sent """
        with self.assertRaises(TypeError):
            HashtagsInput(dict(add='hashtag1', remove='hashtag2'))


class ReviewInputEncoderTestCase(unittest.TestCase):
    """ Test cases for ReviewInputEncoder """

    def test_review_input_encoder(self):
        """ Verify a Review can be encoded """
        review_input = ReviewInput('Mock Review', dict(Verified=LabelVerified.NO_SCORE))
        data = json.dumps(review_input.__dict__, cls=ReviewInputEncoder).encode('utf8')

        # Data output is encoded
        self.assertIsInstance(data, bytes)

        # The output is not None
        self.assertIsNotNone(data)

    def test_review_input_unencodable(self):
        """ Unencodable objects must throw an TypeError """

        with self.assertRaises(TypeError):
            json.dumps(object.__dict__, cls=ReviewInputEncoder).encode('utf8')


if __name__ == '__main__':  # pragma: no cover
    unittest.main()
