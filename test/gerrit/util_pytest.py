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
# * Filename:     gerrit/util_pytest.py
# *
# * Description:
# *
# *****************************************************************************
"""
import unittest
from unittest import mock

from cmlib.documents.package_owner_report import exclude_uuid
from cmlib.gerrit.command import GerritCommand
from cmlib.gerrit.review import ChangeInfo
from cmlib.gerrit.util import copyright_file_filter, get_owners, dependency_overlap
from cmlib.gerrit.util import get_dependency_list_from_commit_msg, get_flags_list_from_commit_msg
from cmlib.gerrit.util import generate_depends_pattern
from cmlib.gerrit.util import is_valid_commit_msg
from cmlib.gerrit.util import remove_tags_references
from cmlib.repo.util import DEPENDS_PATTERN_STR
from cmlib.util.util import COMMIT_MSG_PATH

ADDED_STATS = {'status': 'A', 'lines_inserted': 62, 'size_delta': 3588, 'size': 3588}


class CopyrightFileFilterTestCase(unittest.TestCase):
    """ Test for functions associated to copyright_file_filter"""

    def test_copyright_file_filter(self):
        """ Check for default behaviour """
        with self.assertRaises(TypeError):
            copyright_file_filter(None)

    def test_copyright_file_filter_required_copyright(self):
        """ Check default header and source files added """
        files = [
            ('dummy.h', ADDED_STATS),
            ('dummy.c', ADDED_STATS),
            ('pfm', ADDED_STATS),
            ('conti/audio-controller.mk', ADDED_STATS),
            ('conti/conti-fs.mk', ADDED_STATS),
            ('recipes-system/conti-nad/0001-TP123-Remove.patch', ADDED_STATS),
        ]
        for file in files:
            with self.subTest(file):
                self.assertIsNotNone(copyright_file_filter(file))

    def test_copyright_file_filter_not_required_copyright(self):
        """ Test for a pattern matches in the exclusion list """
        files = [
            (COMMIT_MSG_PATH, None),
            ('fsskel/etc/licenses/800-899-jun-2022-3996224509.pfm', ADDED_STATS),
            ('fsskel/etc/modules-load.d/caamdev.conf', ADDED_STATS),
            ('qualcomm/qcom-bsp.mk', ADDED_STATS),
            ('opensource/systemd.mk', ADDED_STATS),
            ('target/modemap/tst/etc/ssh_host_ed25519_key', ADDED_STATS),
            ('target/modemap/tst/etc/ssh_host_ed25519_key.pub', ADDED_STATS),
            # Bitbake
            ('classes/git.bbclass', ADDED_STATS),
            ('recipes/alsa-intf/alsa-intf_git.bb', ADDED_STATS),
            ('recipes/alsa-intf/alsa-intf_git.bbappend', ADDED_STATS),
            ('recipes-system/conti-nad/conti-nad.inc', ADDED_STATS),
            ('recipes-system/conti-nad/files/0001-TP123-Remove.patch', ADDED_STATS),
        ]
        for file in files:
            with self.subTest(file):
                self.assertIsNone(copyright_file_filter(file))


class ValidCommitMsgTestCase(unittest.TestCase):
    """ Test for functions associated to is_valid_commit_msg"""

    def test_is_valid_commit_msg(self):
        """ Default scenario with no arguments called """
        self.assertFalse(is_valid_commit_msg(None))

    def test_is_valid_commit_msg_valid_message(self):
        """ Default scenario with a regular commit message sent """
        content = 'TICKET-ID: COMMIT-HEADER\n\nCOMMIT-MSG\nChange-Id: HASH\n'

        message = {
            'content_type': 'text/x-gerrit-commit-message; charset=UTF-8',
            'content': content
        }
        self.assertTrue(is_valid_commit_msg(message))

    def test_is_valid_commit_msg_valid_oneline_message(self):
        """ Default scenario with a regular commit message sent """
        content = 'TICKET-ID: COMMIT-HEADER'

        message = {
            'content_type': 'text/x-gerrit-commit-message; charset=UTF-8',
            'content': content
        }
        self.assertTrue(is_valid_commit_msg(message))

    def test_is_valid_commit_msg_valid_no_content(self):
        """ Default scenario with no content key """
        message = {
            'content_type': 'text/x-gerrit-commit-message; charset=UTF-8',
        }
        self.assertFalse(is_valid_commit_msg(message))

    def test_is_valid_commit_msg_valid_empty_content(self):
        """ Default scenario with empty conent """
        content = ''
        message = {
            'content_type': 'text/x-gerrit-commit-message; charset=UTF-8',
            'content': content
        }
        self.assertFalse(is_valid_commit_msg(message))

    def test_is_valid_commit_msg_no_newline_after_header(self):
        """ Default scenario with no newline after the commit header """
        content = 'TICKET-ID: COMMIT-HEADER\nCOMMIT-MSG\nChange-Id: HASH\n'

        message = {
            'content_type': 'text/x-gerrit-commit-message; charset=UTF-8',
            'content': content
        }
        self.assertFalse(is_valid_commit_msg(message))


class RemoveTagsReferencesTestCase(unittest.TestCase):
    """ Test for functions associated to remove_tags_references """

    def test_remove_tags_references(self):
        """ Test default case for an emtpy dictionary """
        empty_dictionary = dict()
        self.assertDictEqual(empty_dictionary, remove_tags_references(empty_dictionary))

    def test_remove_tags_references_no_tags(self):
        """ Test nothing gets filtered in case no reference to tags is made """
        dictionary = {
            'refs/*': None,
            'refs/heads/aivc/master': None,
            'refs/heads/conmod-cm': None,
        }
        self.assertDictEqual(dictionary, remove_tags_references(dictionary))

    def test_remove_tags_references_with_tags(self):
        """ Test nothing gets filtered in case no reference to tags is made """
        dictionary = {
            'refs/*': None,
            'refs/heads/aivc/master': None,
            'refs/heads/conmod-cm': None,
            'refs/tags/*': None,
        }
        self.assertNotEqual(dictionary, remove_tags_references(dictionary))


class GetOwnersTestCase(unittest.TestCase):
    """ Test for functions associated to get_owners """

    def test_get_owners(self):
        """ Check default behaviour """
        handler = mock.create_autospec(GerritCommand)
        package = 'p1/project/otp/manifest'

        # For now the responses are emtpy till we develop the scenario to cover them all
        package_owners = get_owners(handler, package, exclude_uuid, translate_uuid=True)

        self.assertIsInstance(package_owners, set)


class DependencyOverlapTestCase(unittest.TestCase):
    """ Test cases for dependency_overlap """

    def test_dependency_overlap(self):
        """ Check for non-collision with two different objects """
        review = mock.MagicMock()
        dependencies = [mock.MagicMock()]

        collision = dependency_overlap(review, dependencies)

        # Collision against itself
        self.assertFalse(collision)

    def test_dependency_overlap_no_dependencies(self):
        """ Check for a non collision against an empty list"""
        review = mock.MagicMock()
        collision = dependency_overlap(review, [])

        # No collision expected
        self.assertFalse(collision)

    def test_dependency_overlap_itself(self):
        """ Check for a collision against a list containing itself """
        review = mock.MagicMock()
        collision = dependency_overlap(review, [review])

        # Collision against itself
        self.assertTrue(collision)

    def test_dependency_overlap_duplicated(self):
        """ Test when dependencies collide with the same project at least once """

        # Prepare the scenario
        review = mock.create_autospec(ChangeInfo)
        review.branch = 'otp-framework-modemap-3.y'
        review.project = 'p1/project/otp-framework/manifest'

        dependencies = [
            mock.MagicMock(branch='otp-3.y', project='p1/package/conti/conti-swl'),
            mock.MagicMock(branch='master', project='p1/package/conti/conti-swl-ua-xdelta'),
            mock.MagicMock(branch='otp-3.y', project='p1/package/conti/conti-swl'),
        ]

        # Action!
        collision = dependency_overlap(review, dependencies)

        # Collision between dependencies
        self.assertTrue(collision)

    def test_dependency_overlap_duplicated_project_multiple_branch(self):
        """ Test when dependencies are mixed between branches """

        # Prepare the scenario
        project_specs = 'p1/project/vivace/specs'

        review = mock.create_autospec(ChangeInfo)
        review.branch = 'otp-imx8-sa515m-le-2-1-3.y'
        review.project = project_specs

        dependencies = [
            mock.MagicMock(branch='otp-3.y', project=project_specs)
        ]

        collision = dependency_overlap(review, dependencies)

        # Collision between dependencies
        self.assertFalse(collision)


class GetDependencyListFromCommitMsg(unittest.TestCase):
    """ Test cases for get_dependency_list_from_commit_msg """

    def test_get_dependency_list_from_commit_msg(self):
        """ Check a simple commit message """
        handler = mock.MagicMock()
        change_id = 'I677bf81b0e29f9cfbaa877db2ee46255bb1c7324'
        message = {
            'content_type': 'text/x-gerrit-commit-message; charset=UTF-8',
            'content': 'TP-76233: msg \nChange-Id: {}'.format(change_id)
        }

        with mock.patch('cmlib.gerrit.util.calculate_dependency') as calculate_dependency_mock:
            dependency_list = get_dependency_list_from_commit_msg(handler, change_id, message)

        # Check that no dependencies are calculated
        self.assertFalse(calculate_dependency_mock.called)

        # Check the results are emtpy
        self.assertIsInstance(dependency_list, list)
        self.assertListEqual([], dependency_list)

    def test_get_dependency_list_from_commit_msg_depends(self):
        """ Check a simple commit message with one dependency """
        handler = mock.MagicMock()
        change_id = 'I677bf81b0e29f9cfbaa877db2ee46255bb1c7324'
        message = {
            'content_type': 'text/x-gerrit-commit-message; charset=UTF-8',
            'content': 'TP-76233: msg \n\nDepends-On: 2021578\nChange-Id: {}'.format(change_id)
        }

        with mock.patch('cmlib.gerrit.util.calculate_dependency') as calculate_dependency_mock:
            calculate_dependency_mock.return_value = [
                '2021578',
                'Id45bf46aefcb8f69b45f6ebbd3bc0e0386a0d40c',
                'I7e8de3e62124154835e8d00f306178e884ae799c',
            ]
            dependency_list = get_dependency_list_from_commit_msg(handler, change_id, message)

        # Check that dependencies are calculated
        self.assertTrue(calculate_dependency_mock.called)

        # Check the results are emtpy
        self.assertIsInstance(dependency_list, list)
        self.assertNotEqual(0, len(dependency_list))

    def test_get_dependency_list_from_commit_msg_depends_release_id_present(self):
        """ Test that given a release id the depends is accepted """

        handler = mock.MagicMock()
        release = 'otp-imx8-3.y'
        change_id = 'Ib237d30a9bf397f22dff5cf91a7e1ed4ae8ddf55'
        msg = {
            'content_type': 'text/x-gerrit-commit-message; charset=UTF-8',
            'content': 'TP-1: M\n\nDepends_{}: 21495\nChange-Id: {}\n'.format(release, change_id)
        }

        with mock.patch('cmlib.gerrit.util.calculate_dependency') as calculate_dependency_mock:
            calculate_dependency_mock.return_value = [
                'Ia2885c5c66ae214d1e6d6e6cc3cc9aa417e46051',
            ]
            dependency_list = get_dependency_list_from_commit_msg(handler, change_id, msg, release)

        # Check that dependencies are calculated
        self.assertTrue(calculate_dependency_mock.called)

        # Check the results are emtpy
        self.assertIsInstance(dependency_list, list)
        self.assertNotEqual(0, len(dependency_list))

    def test_get_dependency_list_from_commit_msg_depends_release_id_not_present(self):
        """ Test that given a release id the depends is accepted for a regular dependency """

        handler = mock.MagicMock()
        release = 'otp-imx8-3.y'
        change_id = 'Ib237d30a9bf397f22dff5cf91a7e1ed4ae8ddf55'
        msg = {
            'content_type': 'text/x-gerrit-commit-message; charset=UTF-8',
            'content': 'TP-1: M\n\nDepends-on: 21495\nChange-Id: {}\n'.format(change_id)
        }

        with mock.patch('cmlib.gerrit.util.calculate_dependency') as calculate_dependency_mock:
            calculate_dependency_mock.return_value = [
                'Ia2885c5c66ae214d1e6d6e6cc3cc9aa417e46051',
            ]
            dependency_list = get_dependency_list_from_commit_msg(handler, change_id, msg, release)

        # Check that dependencies are calculated
        self.assertTrue(calculate_dependency_mock.called)

        # Check the results are emtpy
        self.assertIsInstance(dependency_list, list)
        self.assertNotEqual(0, len(dependency_list))

    def test_get_dependency_list_from_commit_msg_depends_release_id_mismatch(self):
        """ Test that given a release id the depends is rejected if there's no match """

        handler = mock.MagicMock()
        release_id = 'otp-imx8-3.y'
        change_id = 'Ib237d30a9bf397f22dff5cf91a7e1ed4ae8ddf55'
        message = {
            'content_type': 'text/x-gerrit-commit-message; charset=UTF-8',
            'content': 'TP-1: M\n\nDepends-on_otp-sa415m-3.y: 25\nChange-Id: {}\n'.format(change_id)
        }

        with mock.patch('cmlib.gerrit.util.calculate_dependency') as calculate_dependency_mock:
            get_dependency_list_from_commit_msg(handler, change_id, message, release_id)

        # Check that dependencies are calculated
        self.assertFalse(calculate_dependency_mock.called)


class GetFlagsListFromCommitMsg(unittest.TestCase):
    """ Test cases for get_flags_list_from_commit_msg """

    def test_get_flags_list_from_commit_msg(self):
        """ Check default behaviour """
        expected = ['no-owner', 'OTP_HOST_VERSION=otp-host-meson-3.397.0']
        message = {
            'content_type': 'text/x-gerrit-commit-message; charset=UTF-8',
            'content': """
                TP-77189: Test build on otp-host-meson-3.397.0

                Flags: no-owner
                Flags: OTP_HOST_VERSION=otp-host-meson-3.397.0
                Change-Id: Idae27fa0f498ccbf11cded6edb4f02264442c018
            """
        }
        flags_list = get_flags_list_from_commit_msg(message)

        self.assertListEqual(flags_list, expected)


class GenerateDependsPatternTestCase(unittest.TestCase):
    """ Test cases for generate_depends_pattern """

    def test_generate_depends_pattern(self):
        """Empty patterns deliver the default depends format """
        depends_pattern = generate_depends_pattern()

        # Action
        self.assertEqual(depends_pattern.pattern, DEPENDS_PATTERN_STR + ':')
        # There should be none '_'
        self.assertEqual(depends_pattern.pattern.count('_'), 0)

    def test_generate_depends_pattern_release(self):
        """Empty patterns deliver the default depends format """
        release_id = 'otp-imx8-3.y'
        depends_pattern = generate_depends_pattern(release_id)

        # Action
        self.assertTrue(release_id in depends_pattern.pattern)
        # There should be only one '_'
        self.assertEqual(depends_pattern.pattern.count('_'), 1)


if __name__ == '__main__':  # pragma: no cover
    unittest.main()
