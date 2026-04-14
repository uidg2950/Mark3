#!/usr/bin/python
"""
# **************************************************************************************************
# *
# * (c) 2020-2025 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     repo/util_pytest.py
# *
# * Description:
# *     This library contains helper functions to parse and analyse repositories metadata
# *
# **************************************************************************************************
"""
import unittest
from unittest import mock

from cmlib.gerrit.change import RelatedChangesInfo
from cmlib.gerrit.revision import Revision
from cmlib.repo.util import get_branch_priority_map, get_manifest_file_options
from cmlib.repo.util import get_ticket_list, get_download_type
from cmlib.repo.util import HAL_MANIFEST_FILE_NAME, FRAMEWORK_MANIFEST_FILE_NAME


class GetBranchPriorityMapTestCase(unittest.TestCase):
    """ Test the functions dedicated to read and parse repositories metadata """

    def test_get_branch_priority_map_is_dict(self):
        """ Check that it returns a dictionary """
        self.assertIsInstance(get_branch_priority_map(), dict)

    def test_get_branch_priority_map_results_are_int(self):
        """ Check that all the values are integers """
        elements = get_branch_priority_map().values()
        self.assertTrue(all(isinstance(e, int) for e in elements))

    def test_get_branch_priority_map_results_is_complete(self):
        """ Check that are no elements are being removed """
        elements = get_branch_priority_map()
        last_value = [i for i, k in enumerate(elements)]
        self.assertEqual(len(elements), last_value[-1] + 1)


class GetManifestFileOptionsTestCase(unittest.TestCase):
    """ Test for get_manifest_file_options """

    def test_get_manifest_file_options(self):
        """ Test default behavior """
        tests = [
            ('origin/otp-mdm9x28-2.y', 'otp-manifest'),
            ('origin/otp-mdm9x28-le-2-4-2.y', 'otp-manifest'),
            ('origin/otp-mdm9x50-2.y', 'otp-manifest'),
            ('origin/otp-imx8-3.y', 'otp-manifest'),
            ('origin/otp-imx8-sa515m-3.y', 'otp-manifest'),
            ('origin/otp-sa415m-3.y', 'otp-manifest'),
            ('origin/otp-sa415m-sop-3.y', 'otp-manifest'),
            ('origin/otp-sa415m-sop2-3.y', 'otp-manifest'),
            ('origin/otp-sa415m-sop3-3.y', 'otp-manifest'),
            ('origin/otp-sa415m-sop4-3.y', 'otp-manifest'),
            ('origin/otp-sa515m-thick-3.y', 'otp-manifest'),
            ('origin/otp-sa515m-le-2-1-3.y', 'otp-manifest'),
            ('origin/otp-sa515m-le-2-1-sop-3.y', 'otp-manifest'),
            ('origin/otp-sa515m-le-2-1-sop2-3.y', 'otp-manifest'),
            ('origin/otp-sa515m-le-2-1-sop3-3.y', 'otp-manifest'),
            ('origin/otp-sa515m-le-2-1-sop4-3.y', 'otp-manifest'),
            ('origin/otp-sa515m-le-2-1-sop5-3.y', 'otp-manifest'),
            ('origin/otp-toolchain-mdm9x28-1.y', 'otp-toolchain-manifest'),
        ]

        for branch, gitdir in tests:
            with self.subTest(branch):
                manifests = get_manifest_file_options(branch, gitdir)

                # Check that a list is returned
                self.assertIsInstance(manifests, list)
                # Check that the list has contents
                self.assertGreater(len(manifests), 0)

    def test_get_manifest_file_options_hal(self):
        """ Test default behavior """

        tests = [
            ('origin/otp-hal-mdm9x28-1.y', 'otp-hal-manifest'),
            ('origin/otp-hal-mdm9x50-1.y', 'otp-hal-manifest'),
            ('origin/otp-hal-imx8-3.y', 'otp-hal-manifest'),
            ('origin/otp-hal-imx8-sa515m-3.y', 'otp-hal-manifest'),
            ('origin/otp-hal-sa415m-3.y', 'otp-hal-manifest'),
            ('origin/otp-hal-sa515m-thick-3.y', 'otp-hal-manifest'),
            ('origin/otp-hal-sa515m-le-2-1-sop4-3.y', 'otp-hal-manifest'),
            ('origin/otp-hal-sa515m-le-2-1-sop5-3.y', 'otp-hal-manifest'),
        ]

        for branch, gitdir in tests:
            with self.subTest(branch):
                manifests = get_manifest_file_options(branch, gitdir)

                # Check that a list is returned
                self.assertIsInstance(manifests, list)

                # Check that the list has contents
                self.assertListEqual([HAL_MANIFEST_FILE_NAME], manifests)

    def test_get_manifest_file_options_framework(self):
        """ Test default behavior """
        tests = [
            ('origin/otp-framework-1.y', 'otp-framework-manifest'),
            ('origin/otp-framework-1.y', 'otp-framework-manifest'),
            ('origin/otp-framework-extap-3.y', 'otp-framework-manifest'),
            ('origin/otp-framework-extap-3.y', 'otp-framework-manifest'),
            ('origin/otp-framework-modemap-3.y', 'otp-framework-manifest'),
            ('origin/otp-framework-modemap-sa515m-3.y', 'otp-framework-manifest'),
            ('origin/otp-framework-modemap-5g-sop4-3.y', 'otp-framework-manifest'),
            ('origin/otp-framework-modemap-5g-sop5-3.y', 'otp-framework-manifest'),
        ]

        for branch, gitdir in tests:
            with self.subTest(branch):
                manifests = get_manifest_file_options(branch, gitdir)

                # Check that a list is returned
                self.assertIsInstance(manifests, list)

                # Check that the list has contents
                self.assertListEqual([FRAMEWORK_MANIFEST_FILE_NAME], manifests)


class GetTicketListTestCase(unittest.TestCase):
    """ Test cases for get_ticket_list """

    def test_get_ticket_list_empty(self):
        """ Check default behaviour on empty list """
        ticket_list = get_ticket_list('')

        # Verify return is a List
        self.assertIsInstance(ticket_list, list)

        # No tickets found
        self.assertEqual(len(ticket_list), 0)

    def test_get_ticket_list_single(self):
        """ Check default behaviour for a single ticket """
        tickets = ['TP-68940', 'DRT15-1']
        for ticket in tickets:
            with self.subTest(ticket):
                commit_header = '{}: COMMIT_MSG'.format(ticket)
                ticket_list = get_ticket_list(commit_header)

                # Verify return is a List
                self.assertIsInstance(ticket_list, list)

                # One ticket found
                self.assertListEqual(ticket_list, [ticket])

    def test_get_ticket_list_rejected(self):
        """ Check default behaviour for non accepted tickets """
        tickets = ['TP-0']
        for ticket in tickets:
            with self.subTest(ticket):
                commit_header = '{}: COMMIT_MSG'.format(ticket)
                ticket_list = get_ticket_list(commit_header)

                # Verify return is a List
                self.assertIsInstance(ticket_list, list)

                # No tickets found
                self.assertListEqual(ticket_list, [])


class GetDownloadTypeTestCase(unittest.TestCase):
    """ Test cases for get_download_type """

    def test_get_download_type(self):
        """ Test the default case """
        attrs = {}
        current_revision = Revision(attrs)
        related_changes = RelatedChangesInfo(attrs)

        # Action
        repo_download_type = get_download_type(current_revision, related_changes)
        self.assertEqual('cherry-pick', repo_download_type)

    def test_get_download_type_merge_commit(self):
        """ Merge commit does not apply for cherry-picks """
        attrs = {'parents': [dict(), dict()]}
        current_revision = Revision(attrs)
        related_changes = mock.Mock()

        # Action
        repo_download_type = get_download_type(current_revision, related_changes)
        self.assertEqual('checkout', repo_download_type)

    def test_get_download_type_related_changes(self):
        """ When related changes appear go for a checkout as it brings all the dependent ones"""
        attrs = {}
        current_revision = Revision(attrs)
        changes = dict(changes=mock.Mock())
        related_changes = RelatedChangesInfo(changes)

        # Action
        repo_download_type = get_download_type(current_revision, related_changes)
        self.assertEqual('checkout', repo_download_type)

if __name__ == '__main__':  # pragma: no cover
    unittest.main()
