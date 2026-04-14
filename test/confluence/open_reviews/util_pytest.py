#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2020-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename: open_reviews/util_pytest.py
# *
# *
# * Description: Test for open_reviews/util.py
# *
# *****************************************************************************
"""
from datetime import datetime, timedelta
from unittest import mock, TestCase, main

from cmlib.confluence.open_reviews.util import is_change_expired, EXPIRED_BY_DAYS, get_owner
from cmlib.gerrit.accounts import AccountInfo


class GetOwnerTestCase(TestCase):
    """ Test Cases for get_owner """

    def setUp(self) -> None:
        self.cache = dict()
        self.review = mock.MagicMock()
        self.handler = mock.MagicMock()

        self.account_id = 26865
        self.owner_name = "Cosme Fulanito"
        attrs = {'_account_id': self.account_id, 'name': self.owner_name}
        self.account_info = AccountInfo(attrs)

        self.handler.get_account = mock.MagicMock(return_value=self.account_info)

    def test_get_owner(self):
        """ Check null values are passed """
        with self.assertRaises(AttributeError):
            get_owner(None, None, None)

    def test_get_owner_not_cached(self):
        """ Check that the handler is called once """
        # Prepare data
        self.review.owner.account_id = self.account_id

        # Make the call
        owner = get_owner(self.review, self.cache, self.handler)

        # Check we retrieve results
        self.assertEqual(owner.account_id, self.account_id)
        self.assertEqual(owner.name, self.owner_name)

        # Check the handler was used
        self.handler.get_account.assert_called_with(self.account_id)

    def test_get_owner_cached(self):
        """ Check that the handler is not called """
        # Prepare data
        self.cache = {self.account_id: self.account_info}
        self.review.owner.account_id = self.account_id

        # Make the call
        owner = get_owner(self.review, self.cache, self.handler)

        # Check we retrieve results
        self.assertEqual(owner.account_id, self.account_id)
        self.assertEqual(owner.name, self.owner_name)

        # The handler should have not been used at all
        self.handler.get_account.assert_not_called()


class IsChangeExpiredTestCase(TestCase):
    """  Test Cases for is_change_expired """

    def setUp(self):
        self.now = datetime.now()
        self.review = mock.Mock()

    def test_is_change_expired(self):
        """ Check no arguments are sent """
        with self.assertRaises(AttributeError):
            is_change_expired(None)

    def test_is_change_expired_not_approved(self):
        """ Check for a review not approved """
        self.review.labels = {
            'Verified': dict()
        }
        self.assertFalse(is_change_expired(self.review))

    def test_is_change_expired_today(self):
        """ Check for a review which was updated right now """
        self.review.last_updated_datetime = self.now
        self.review.labels = {
            'Verified': {
                'approved': mock.MagicMock(),
                'all': [],
                'default_value': 0
            }
        }
        self.assertFalse(is_change_expired(self.review))

    def test_is_change_expired_by_exact_expired(self):
        """ Check for a review which was updated right now """
        expires = EXPIRED_BY_DAYS
        self.review.last_updated_datetime = (self.now - timedelta(days=expires))
        self.review.labels = {
            'Verified': {
                'approved': mock.MagicMock(),
                'all': [],
                'default_value': 0
            }
        }
        self.assertTrue(is_change_expired(self.review))

    def test_is_change_expired_by_one_day(self):
        """ Check for a review which was updated right now """
        expires = EXPIRED_BY_DAYS + 1
        self.review.last_updated_datetime = (self.now - timedelta(days=expires))
        self.review.labels = {
            'Verified': {
                'approved': mock.MagicMock(),
                'all': [],
                'default_value': 0
            }
        }
        self.assertTrue(is_change_expired(self.review))

    def test_is_change_expired_before_one_day(self):
        """ Check for a review which was updated one day before expiration """
        expires = EXPIRED_BY_DAYS - 1
        self.review.last_updated_datetime = (self.now - timedelta(days=expires))
        self.review.labels = {
            'Verified': {
                'approved': mock.MagicMock(),
                'all': [],
                'default_value': 0
            }
        }
        self.assertFalse(is_change_expired(self.review))


if __name__ == '__main__':  # pragma: no cover
    main()
