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
# * Filename:     gerrit/accounts_pytest.py
# *
# * Description: Test Cases for gerrit/accounts.py
# *
# *****************************************************************************
"""
import unittest

from cmlib.gerrit.accounts import AccountDetailInfo, AccountInfo

ACCOUNT_INFO_TEMPLATE = {
    '_account_id': 12345,
    'name': 'Joe Doe',
    'email': 'Joe.Doe@continental-corporation.com',
    'secondary_emails': 'Joe.Doe@continental-corporation.com',
    'username': 'joedoe',
    '_more_accounts': False
}


class AccountInfoTestCase(unittest.TestCase):
    """ Test cases for AccountInfo """
    def setUp(self) -> None:
        """ Default values """
        self.default_value = None

        # Test comparison
        self.account1 = AccountInfo({'_account_id': 1})
        self.account2 = AccountInfo({'_account_id': 2})

    def test_account_info_empty(self):
        """ Check for empty instantiation """
        account_info = AccountInfo()
        for attribute, value in vars(account_info).items():
            # Check that all attributes are None
            with self.subTest(attribute):
                self.assertEqual(value, self.default_value)

    def test_account_info_default(self):
        """ Check for default instantiation """
        attrs = dict()
        account_info = AccountInfo(attrs)
        for attribute, value in vars(account_info).items():
            with self.subTest(attribute):
                self.assertEqual(value, self.default_value)

    def test_account_info(self):
        """ Check for full instance """
        account_info = AccountInfo(ACCOUNT_INFO_TEMPLATE)
        for attribute, value in vars(account_info).items():
            # Check that all attributes are set
            with self.subTest(attribute):
                self.assertIsNotNone(value)

    def test_account_info_lt(self):
        """ Verify less than """
        self.assertLess(self.account1, self.account2)

    def test_account_info_lt_negative(self):
        """ Verify less than  is false when items are the same """
        self.assertFalse(self.account1 < self.account1)

    def test_account_info_le(self):
        """ Verify less or equal than is false qhe """
        self.assertLessEqual(self.account1, self.account1)

    def test_account_info_eq(self):
        """ Verify equals """
        self.assertEqual(self.account1, self.account1)

    def test_account_info_ne(self):
        """ Verify not equals """
        self.assertNotEqual(self.account1, self.account2)

    def test_account_info_ge(self):
        """ Verify Greater or equal than """
        self.assertGreaterEqual(self.account1, self.account1)

    def test_account_info_gt(self):
        """ Verify Greater than """
        self.assertGreater(self.account2, self.account1)


class AccountDetailInfoTestCase(unittest.TestCase):
    """ Test for functions associated to AccountDetailInfo """

    def test_account_detail_info(self):
        """ Check for instantiation """
        attrs = {
            '_account_id': 1,
            'email': 'TelPlatTesting.07_TQ_FA@continental-corporation.com',
            'name': 'Jenkins Automation',
            'registered_on': '2016-06-24 10:03:38.000000000',
            'secondary_emails': [],
            'username': 'uidg4627',
        }
        account_detail_info = AccountDetailInfo(attrs)

        # Verify we descend from AccountInfo
        self.assertIsInstance(account_detail_info, AccountInfo)

        # Check for registered_on is mandatory
        self.assertIsNotNone(account_detail_info.registered_on)

    def test_account_detail_info_empty(self):
        """ Check for empty instantiation """
        attrs = dict()
        account_detail_info = AccountDetailInfo(attrs)
        for attribute, value in vars(account_detail_info).items():
            # Check that all attributes are None
            with self.subTest(attribute):
                self.assertIsNone(value)


if __name__ == '__main__':  # pragma: no cover
    unittest.main()
