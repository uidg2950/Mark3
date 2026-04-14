#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2020 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     util/git_pytest.py
# *
# * Description:
# *
# *****************************************************************************
"""
from datetime import datetime
from unittest import main, TestCase, mock

from cmlib.util.git import get_commit_date, revision_allows_changes


class GetCommitDate(TestCase):
    """ Test Cases for get_commit_date """

    def setUp(self) -> None:
        self.git_dir = '.git'

    def test_get_commit_date(self):
        """ Check default behaviour when None is provided """
        self.assertIsNone(get_commit_date(None))

    def test_get_commit_date_empty_timestamp(self):
        """ Check default behaviour when a single timestamp is sent """
        date_mock = ''

        with mock.patch('cmlib.util.git.execute_cmd') as execute_cmd_mock:
            execute_cmd_mock.return_value = date_mock
            results = get_commit_date(self.git_dir)

        # Return values is a list
        self.assertIsInstance(results, list)

    def test_get_commit_date_single_timestamp(self):
        """ Check default behaviour when a single timestamp is sent """
        date_mock = '1595989863\n'  # 2020-07-28 21:31:03

        with mock.patch('cmlib.util.git.execute_cmd') as execute_cmd_mock:
            execute_cmd_mock.return_value = date_mock
            results = get_commit_date(self.git_dir)

        # Return values is a list
        self.assertIsInstance(results, list)

        # Check returned values are datetime
        for result in results:
            with self.subTest(result):
                self.assertIsInstance(result, datetime)


class RevisionAllowsChangesTestCase(TestCase):
    """ Test Cases for revision_allows_changes """

    def test_is_fixed_revision_None(self):
        """ Check for an empty value """
        with self.assertRaises(TypeError):
            revision_allows_changes(None)

    def test_is_fixed_revision_master(self):
        """ Check for master revision """
        revision = "master"
        self.assertTrue(revision_allows_changes(revision))

    def test_is_fixed_revision_tag(self):
        """ Check for a tag """
        revision = "refs/tags/v1"
        self.assertFalse(revision_allows_changes(revision))

    def test_is_fixed_revision_hash(self):
        """ Check for a generated hash """
        revision = 'da39a3ee5e6b4b0d3255bfef95601890afd80709'
        self.assertFalse(revision_allows_changes(revision))


if __name__ == '__main__':  # pragma: no cover
    main()
