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
# * Filename:     gerrit/command_pytest.py
# *
# * Description:    Test commands to check for gerrit connectivity
# *
# *****************************************************************************
"""
from functools import reduce
from unittest import TestCase, main, mock
from unittest.mock import mock_open

from urllib.error import HTTPError
from http.client import UNPROCESSABLE_ENTITY

from cmlib.gerrit.accounts import AccountInfo
from cmlib.gerrit.command import GerritCommand, TokenNotFound
from cmlib.gerrit.labels import LabelVerified
from cmlib.gerrit.project import ProjectInfo
from cmlib.gerrit.review import ReviewInput


class GerritCommandTestCase(TestCase):
    """ Test Commands for GerritCommand """
    def setUp(self) -> None:
        self.gerrit_command = GerritCommand()
        self.branch = 'master'
        self.project = 'p1/project/common/telematics-pipeline'
        self.change_id = 'Ib1408e9176ca87b7407f85c0a582550f333dc658'
        self.change_parameters = [self.change_id, self.project, self.branch]

    def test_gerrit_command(self):
        """ Check default constructor """
        gerrit_command = self.gerrit_command

        # The user gets calculated
        self.assertIsNotNone(gerrit_command.user)

    def test_gerrit_command_no_file(self):
        """ Check exception is created when the credentials are not existing """
        with mock.patch('os.path.exists') as exists_mock:
            exists_mock.return_value = False

            with self.assertRaises(FileNotFoundError):
                GerritCommand()

    def test_gerrit_command_empty_file(self):
        """ Check exception is created when the credentials cannot be unpacked """
        with mock.patch("cmlib.gerrit.command.open", mock_open(read_data='')):

            with self.assertRaises(TokenNotFound):
                GerritCommand()

    def test_gerrit_command_newline_file(self):
        """ Check exception is created when the credentials cannot be unpacked """
        with mock.patch("cmlib.gerrit.command.open", mock_open(read_data='\n')):

            with self.assertRaises(ValueError):
                GerritCommand()

    def test_get_topic(self):
        """ Query topic """
        gerrit_command = self.gerrit_command
        parameters = self.change_parameters

        return_value = "topic1"
        with mock.patch('cmlib.gerrit.command.GerritCommand._send_get') as send_get_mock:
            send_get_mock.return_value = return_value
            topic = gerrit_command.get_topic(*parameters)

        # An attempt to call a GET
        self.assertTrue(send_get_mock.called)
        self.assertEqual(return_value, topic)

    def test_get_hashtags(self):
        """ Query hashtags """
        gerrit_command = self.gerrit_command
        parameters = self.change_parameters

        return_value = ["hashtag1", "hashtag2"]
        with mock.patch('cmlib.gerrit.command.GerritCommand._send_get') as send_get_mock:
            send_get_mock.return_value = return_value
            hashtags = gerrit_command.get_hashtags(*parameters)

        # An attempt to call a GET
        self.assertTrue(send_get_mock.called)
        self.assertEqual(return_value, hashtags)

    def test_set_hashtags(self):
        """ Send hashtags """
        gerrit_command = self.gerrit_command

        # Prepare scenario
        hashtags = {'add': ['hashtag1']}
        expected_hashtags = list(reduce(lambda l, x: l + x, hashtags.values()))

        # Action
        with mock.patch('cmlib.gerrit.command.GerritCommand._send_post') as send_post_mock:
            send_post_mock.return_value = expected_hashtags
            hashtags_list = gerrit_command.set_hashtags(*self.change_parameters, hashtags)

        # An attempt to call a GET
        self.assertTrue(send_post_mock.called)
        self.assertEqual(expected_hashtags, hashtags_list)

    def test_gerrit_command_add_reviewer_empty_email(self):
        """ Check that an account without email is not considered for evaluation """
        gerrit_command = self.gerrit_command

        # Test a minimal account
        account = mock.create_autospec(AccountInfo)

        parameters = self.change_parameters + [account]
        return_value = gerrit_command.add_reviewer(*parameters)

        # In case email is not present do not even try
        self.assertIsNone(return_value)

    def test_gerrit_command_add_reviewer_unprocessable_entity(self):
        """ Check that an UNPROCESSABLE_ENTITY gets reported and passed """
        gerrit_command = GerritCommand()

        branch = 'master'
        package = 'p1/project/common/telematics-pipeline'
        change_id = 'Ib1408e9176ca87b7407f85c0a582550f333dc658'

        # Test a minimal account
        account = mock.create_autospec(AccountInfo)
        account.email = 'cosme.fulanito@continental.com'
        account.account_id = 12312

        with mock.patch('urllib.request.urlopen') as url_mock:
            # Prepare unprocessable exception
            code = UNPROCESSABLE_ENTITY
            message = 'Unprocessable Entity'
            url_mock.side_effect = HTTPError('example.com', code, message, {}, None)

            # Action!
            return_value = gerrit_command.add_reviewer(change_id, package, branch, account)

        # An un-processable should be caught and an empty list should be returned
        self.assertIsInstance(return_value, list)

        # The list should be empty
        self.assertCountEqual(return_value, [])

    def test_list_projects_regex(self):
        """ Check that when a regex is given the response is not empty """
        response = {
            'p1/package/conti/audio-controller': ProjectInfo({
                'id': 'p1%2Fpackage%2Fconti%2Faudio-controller',
                'name': None,
                'state': 'ACTIVE',
                'parent': None,
                'branches': None,
                'web_links': [
                    {
                        'url': 'gitweb?p=p1%2Fpackage%2Fconti%2Faudio-controller.git;a=summary',
                        'name': 'gitweb'
                    },
                    {
                        'target': '_blank',
                        'url': 'plugins/gitiles/p1/package/conti/audio-controller',
                        'name': 'gitiles'
                    }
                ],
                'description': None,
            })
        }

        with mock.patch('cmlib.gerrit.command.GerritCommand._send_get') as send_get_mock:
            send_get_mock.return_value = response

            # Action
            with GerritCommand() as gerrit_command:
                projects = gerrit_command.list_projects(regex='/audio-controller')

            self.assertIsNotNone(projects)

    def test_get_account_str(self):
        """ Verify a str can be sent """
        gerrit_command = self.gerrit_command

        with mock.patch('cmlib.gerrit.command.GerritCommand._send_get') as send_get_mock:
            gerrit_command.get_account(1)

        # Check that the execution went well
        self.assertTrue(send_get_mock.called)

    def test_get_account_int(self):
        """ Verify an int can be sent """
        gerrit_command = self.gerrit_command

        with mock.patch('cmlib.gerrit.command.GerritCommand._send_get') as send_get_mock:
            gerrit_command.get_account('1')

        # Check that the execution went well
        self.assertTrue(send_get_mock.called)

    def test_set_review(self):
        """ Verify a Review is mandatory """
        gerrit_command = self.gerrit_command

        # Forge a Neutral Review
        review_input = ReviewInput('Mock Review', dict(Verified=LabelVerified.NO_SCORE))
        parameters = self.change_parameters + ['current', review_input]

        with mock.patch('cmlib.gerrit.command.GerritCommand._send_post') as send_post_mock:
            gerrit_command.set_review(*parameters)

        # Check that the execution went well
        self.assertTrue(send_post_mock.called)

    def test_set_review_exception(self):
        """ Verify a Review is mandatory """
        gerrit_command = self.gerrit_command
        parameters = self.change_parameters

        with self.assertRaises(Exception):
            gerrit_command.set_review(*parameters)


if __name__ == '__main__':  # pragma: no cover
    main()
