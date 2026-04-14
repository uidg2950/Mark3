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
# * Filename:     telematics_review_pytest.py
# *
# * Description:    Unit Test for functions contained at cmlib.review.telematics_review
# *
# *****************************************************************************
"""
import unittest
from http.client import FORBIDDEN, BAD_REQUEST, RemoteDisconnected
from unittest import mock, TestCase
from urllib.error import HTTPError

from cmlib.django.query import DjangoQuery
from cmlib.django.revisions import Project
from cmlib.gerrit.command import GerritCommand
from cmlib.gerrit.labels import LabelVerified
from cmlib.gerrit.review import ChangeInfo, ReviewResult
from cmlib.gerrit.revision import Revision
from cmlib.review.telematics_review import TelematicsReviewer


class TelematicsReviewerTestCase(TestCase):  # pylint: disable=too-many-public-methods

    """ Test for functions associated to TelematicsReviewer """

    def setUp(self) -> None:
        """ Initializes the GerritCommand """
        self.handler = mock.create_autospec(GerritCommand)
        self.change_id = 'I04e60e2f527dbaba866887a11ae8ae3b8e53781b'

        # Generic changes - Out of Manifest
        self.change_telematics_master = mock.create_autospec(ChangeInfo)
        self.change_telematics_master.current_revision = '98ee3f6162c2899e8be6ef7fdb92fd0a39481ede'
        self.change_telematics_master.topic = None
        change_telematics_master_revision = mock.create_autospec(Revision)
        self.change_telematics_master.revisions = {
            self.change_telematics_master.current_revision: change_telematics_master_revision
        }
        self.change_telematics_master.branch = 'master'
        self.change_telematics_master.project = 'telematics'

        # Layer example
        self.change_meta_conti_master = mock.create_autospec(ChangeInfo)
        self.change_meta_conti_master.current_revision = '98ee3f6162c2899e8be6ef7fdb92fd0a39481ede'
        change_meta_conti_master_revision = mock.create_autospec(Revision)
        self.change_meta_conti_master.revisions = {
            self.change_meta_conti_master.current_revision: change_meta_conti_master_revision
        }
        self.change_meta_conti_master.branch = 'master'
        self.change_meta_conti_master.project = 'p1/package/conti/meta-conti-tp'

        # Conti change
        self.change = mock.create_autospec(ChangeInfo)
        self.change.revisions = dict()
        self.change.current_revision = '98ee3f6162c2899e8be6ef7fdb92fd0a39481ede'
        self.change.branch = 'otp-3.y'
        self.change.project = 'p1/package/conti/conti-nadif'

        # Correct commit_msg
        self.commit_msg_content_mock = {
            'content': 'TP-1234: Hello\nChange-Id: I4dad5edc90f12dfbc8f1f3f9e67b50aabb0962c3',
            'content_type': 'text/x-gerrit-commit-message; charset=UTF-8',
        }

        # Suggested porting - Default values
        self.project_mock = mock.create_autospec(Project)
        self.project_mock.revision = 'master'
        self.project_mock.releases = ['otp-imx8-3.y']

    def test_telematics_reviewer_accepted_review(self):
        """ Verify default value for accepted_review """
        reviewer = TelematicsReviewer(self.handler, self.change_id)
        self.assertTrue(reviewer.accepted_review)
        self.assertEqual(reviewer.verdict, 'PASSED')

    def test_telematics_reviewer_verified(self):
        """ Verify default value for verified """
        reviewer = TelematicsReviewer(self.handler, self.change_id)
        # Default value is to have a NO_SCORE
        self.assertEqual(LabelVerified.NO_SCORE, reviewer.verified)

    def test_telematics_reviewer_set_verified(self):
        """ Verify the value for verified is set """
        # Prepare scenario
        verified_value = LabelVerified.VERIFIED

        # Instantiate
        reviewer = TelematicsReviewer(self.handler, self.change_id)
        reviewer.verified = verified_value

        # Values are set
        self.assertEqual(verified_value, reviewer.verified)

    def test_telematics_reviewer_set_verified_type_exception(self):
        """ Verify the value for verified only accept enum values """
        # Prepare scenario
        tests_probes = [0, '0', '-2', '+2']

        # Instantiate
        reviewer = TelematicsReviewer(self.handler, self.change_id)

        for index, verified_value in enumerate(tests_probes):
            with self.subTest(index):
                # Sent and int value and expect a failure
                with self.assertRaises(TypeError):
                    reviewer.verified = verified_value

    def test_telematics_reviewer_reject_review(self):
        """ Verify that the status is changed """
        reviewer = TelematicsReviewer(self.handler, self.change_id)
        self.assertTrue(reviewer.accepted_review)
        self.assertEqual(reviewer.verdict, 'PASSED')

        # The status for accepted_review needs to change
        reviewer.deny_review()
        self.assertFalse(reviewer.accepted_review)
        self.assertEqual(reviewer.verdict, 'FAILED')

    def test_telematics_reviewer_gerrit_handler(self):
        """ Test with a GerritCommand mock """
        reviewer = TelematicsReviewer(self.handler, self.change_id)

        # Check changes are populated
        self.assertIsNotNone(reviewer.changes)

    def test_telematics_reviewer_get_revision_changes(self):
        """ A second call to get_changes should use the cache """
        reviewer = TelematicsReviewer(self.handler, self.change_id)
        revision_id = reviewer.get_revision()

        # Check changes are populated and a value is returned
        self.assertIsNotNone(reviewer.changes)
        self.assertIsNotNone(revision_id)

    def test_telematics_reviewer_get_revision_lookup_match(self):
        """ A direct match should store the revision """
        handler = mock.create_autospec(GerritCommand)
        handler.query_changes.return_value = [self.change_telematics_master]
        revision_id = self.change_telematics_master.current_revision

        # Action
        reviewer = TelematicsReviewer(handler, self.change_id, revision_id=revision_id)

        # Check the the changes are set
        self.assertListEqual(reviewer.changes, [self.change_telematics_master])
        # Check that the revision is set
        self.assertEqual(reviewer.revision_id, revision_id)

    def test_telematics_reviewer_get_revision_no_match(self):
        """ A direct match should store the revision """
        revision_id = '98ee3f6162c2899e8be6ef7fdb92fd0a39481ede'
        change = mock.create_autospec(ChangeInfo)
        change.revisions = {revision_id: mock.MagicMock()}
        change.current_revision = revision_id
        handler = mock.create_autospec(GerritCommand)
        handler.query_changes.return_value = [change]

        # Action
        reviewer = TelematicsReviewer(handler, self.change_id, revision_id=revision_id + 'a')

        # Check the the changes are set
        self.assertListEqual(reviewer.changes, [change])
        # Check that the revision is set
        self.assertIsNone(reviewer.revision_id)

    def test_telematics_reviewer_get_revision_lookup_for_latest(self):
        """ A last_revision should store the revision """
        handler = mock.create_autospec(GerritCommand)
        handler.query_changes.return_value = [self.change_telematics_master]

        # Action
        reviewer = TelematicsReviewer(handler, self.change_id)

        # Check the the changes are set
        self.assertListEqual(reviewer.changes, [self.change_telematics_master])
        # Check that the revision is set
        self.assertIsNotNone(reviewer.revision_id)

    def test_telematics_reviewer_reset_review_no_votes(self):
        """ Check reset is not performed when not votes have been made """
        reviewer = TelematicsReviewer(self.handler, self.change_id)

        self.handler.list_votes.return_value = {}

        # Check that in case no records are performed do nothing
        reviewer.reset_review()

        self.assertFalse(self.handler.delete_vote.called)

    def test_telematics_reviewer_reset_review_no_label(self):
        """ Check reset is not performed when no label is preset """
        self.handler.query_changes.return_value = [self.change_telematics_master]
        reviewer = TelematicsReviewer(self.handler, self.change_id)

        self.handler.list_votes.return_value = {'Code-Review': 0}

        # Check that in case no records are performed do nothing
        reviewer.reset_review()

        self.assertFalse(self.handler.delete_vote.called)

    def test_telematics_reviewer_reset_review_no_score(self):
        """ Check reset is not performed """
        self.handler.query_changes.return_value = [self.change_telematics_master]
        reviewer = TelematicsReviewer(self.handler, self.change_id)

        self.handler.list_votes.return_value = {'Verified': 0}

        # Check that in case no records are performed do nothing
        reviewer.reset_review()

        self.assertFalse(self.handler.delete_vote.called)

    def test_telematics_reviewer_reset_review_minus_one(self):
        """ Check reset is performed """
        self.handler.query_changes.return_value = [self.change_telematics_master]
        self.handler.list_votes.return_value = {'Verified': -1}
        reviewer = TelematicsReviewer(self.handler, self.change_id)

        # Check that in case no records are performed do nothing
        reviewer.reset_review()

        self.assertTrue(self.handler.delete_vote.called)

    def test_telematics_reviewer_denied_copyright_excluded_project(self):
        """ Check that copyrights are not evaluated """
        handler = mock.create_autospec(GerritCommand)
        handler.query_changes.return_value = [self.change_telematics_master]
        handler.get_content.return_value = self.commit_msg_content_mock

        reviewer = TelematicsReviewer(handler, self.change_id)

        # Check changes are populated and a value is returned
        self.assertListEqual(reviewer.denied_copyright, [])

    def test_telematics_reviewer_denied_copyright_excluded_meta_project(self):
        """ Check that copyrights are not evaluated - bitbake layers """
        handler = mock.create_autospec(GerritCommand)
        handler.query_changes.return_value = [self.change_meta_conti_master]
        handler.get_content.return_value = self.commit_msg_content_mock

        reviewer = TelematicsReviewer(handler, self.change_id)

        # Check changes are populated and a value is returned
        self.assertListEqual(reviewer.denied_copyright, [])

    def test_telematics_reviewer_denied_copyright_revert_commit(self):
        """ Check that copyrights are not evaluated by a revert commit """
        handler = mock.create_autospec(GerritCommand)
        handler.query_changes.return_value = [self.change_telematics_master]

        commit_msg_content_mock = {
            'content': 'This reverts commit\nChange-Id: I4dad5edc90f12dfbc8f1f3f9e67b50aabb0962c3',
            'content_type': 'text/x-gerrit-commit-message; charset=UTF-8',
        }
        handler.get_content.return_value = commit_msg_content_mock

        # Action!
        reviewer = TelematicsReviewer(handler, self.change_id)

        # Check changes are populated and a value is returned
        self.assertListEqual(reviewer.denied_copyright, [])

    def test_telematics_reviewer_denied_copyright_accepted(self):
        """ Check that copyright single entry """
        handler = mock.create_autospec(GerritCommand)
        handler.query_changes.return_value = [self.change]

        makefile_content = dict(content='/* Copyrights (c) 2016', content_type='text/x-c++src')

        handler.get_content.side_effect = [self.commit_msg_content_mock, makefile_content]

        handler.list_files.return_value = {
            'Makefile': dict(lines_deleted=20, size=9035, size_delta=-446, lines_inserted=1),
        }

        # Action!
        reviewer = TelematicsReviewer(handler, self.change_id)

        # Check changes are populated and a value is returned
        self.assertListEqual(reviewer.denied_copyright, [])

    def test_telematics_reviewer_denied_copyright_accepted_symlink(self):
        """ Check that copyright single entry """
        handler = mock.create_autospec(GerritCommand)
        handler.query_changes.return_value = [self.change]

        handler.list_files.return_value = {
            'file': dict(size=8)
        }

        for link in ['x-git/gitlink', 'x-git/symlink']:
            content = dict(content='', content_type=link)
            handler.get_content.side_effect = [self.commit_msg_content_mock, content]

            with self.subTest(link):
                # Action!
                reviewer = TelematicsReviewer(handler, self.change_id)

                # Check changes are populated and a value is returned
                self.assertListEqual(reviewer.denied_copyright, [])

    def test_telematics_reviewer_denied_copyright_denied(self):
        """ Check that copyright single entry """
        handler = mock.create_autospec(GerritCommand)
        handler.query_changes.return_value = [self.change]

        makefile_content = {
            'content': '/* The Linux Foundation. All rights reserved.',
            'content_type': 'text/x-c++src',
        }
        handler.get_content.side_effect = [self.commit_msg_content_mock, makefile_content]

        handler.list_files.return_value = {
            'Makefile': dict(lines_deleted=20, size_delta=-446, size=9035, lines_inserted=1)
        }

        # Action!
        reviewer = TelematicsReviewer(handler, self.change_id)

        # Check changes are populated and a value is returned
        self.assertGreater(len(reviewer.denied_copyright), 0)

    def test_telematics_reviewer_ticket_list(self):
        """ Checks that a commit message has a ticket listed """
        handler = mock.create_autospec(GerritCommand)
        handler.query_changes.return_value = [self.change_telematics_master]
        handler.get_content.return_value = self.commit_msg_content_mock

        reviewer = TelematicsReviewer(handler, self.change_id)

        ticket_count = len(reviewer.ticket_list)
        self.assertGreater(ticket_count, 0)

    @mock.patch.object(DjangoQuery, 'send_get')
    def test_telematics_reviewer_suggested_porting(self, send_get_mock):
        """ Check for suggested porting attachments """
        send_get_mock.return_value = [self.project_mock]

        handler = mock.create_autospec(GerritCommand)
        handler.query_changes.return_value = [self.change]

        reviewer = TelematicsReviewer(handler, self.change_id)
        count_porting = len(reviewer.suggested_porting)

        self.assertGreater(count_porting, 0)

    @mock.patch.object(DjangoQuery, 'send_get')
    def test_telematics_reviewer_suggested_porting_remove_hash(self, send_get_mock):
        """ Check for suggested porting attachments and remove hashes """
        self.project_mock.revision = 'f44ea17720aff9cc45a331000fc5913e1d0e6bb9'
        send_get_mock.return_value = [self.project_mock]

        handler = mock.create_autospec(GerritCommand)
        handler.query_changes.return_value = [self.change]

        reviewer = TelematicsReviewer(handler, self.change_id)
        count_porting = len(reviewer.suggested_porting)

        self.assertEqual(count_porting, 0)

    @mock.patch.object(DjangoQuery, 'send_get')
    def test_telematics_reviewer_print_suggested_porting(self, send_get_mock):
        """ Check that the suggested ports can be translated into a str """
        send_get_mock_return_value = [self.project_mock]
        send_get_mock.return_value = send_get_mock_return_value

        handler = mock.create_autospec(GerritCommand)
        handler.query_changes.return_value = [self.change]

        reviewer = TelematicsReviewer(handler, self.change_id)
        suggested_porting = reviewer.print_suggested_porting()

        # Always return a str
        self.assertIsInstance(suggested_porting, str)

        # The number of lines should be equal to the name of suggestions
        self.assertEqual(len(send_get_mock_return_value), len(suggested_porting.splitlines()))

    def test_telematics_reviewer_topic(self):
        """ Check that if no value is set we ask the remote for it """

        handler = mock.create_autospec(GerritCommand)
        handler.query_changes.return_value = [self.change_telematics_master]
        expected = r'test_telematics_reviewer_topic'
        handler.get_topic.side_effect = [expected, r'']
        revision_id = self.change_telematics_master.current_revision

        # Action
        reviewer = TelematicsReviewer(handler, self.change_id, revision_id=revision_id)

        # Action
        self.assertEqual(expected, reviewer.topic)
        self.assertTrue(handler.get_topic.called)

    def test_telematics_reviewer_topic_cached_from_revision(self):
        """ Check that a if a value is already present in the CacheInfo its value is used """
        handler = mock.create_autospec(GerritCommand)
        expected = r'test_telematics_reviewer_topic_cached_from_revision'

        # Update topic in the cached ChangeInfo
        self.change_telematics_master.topic = expected
        handler.query_changes.return_value = [self.change_telematics_master]
        handler.get_topic.side_effect = [expected, r'']
        revision_id = self.change_telematics_master.current_revision

        # Action
        reviewer = TelematicsReviewer(handler, self.change_id, revision_id=revision_id)

        # Action
        self.assertEqual(expected, reviewer.topic)
        self.assertFalse(handler.get_topic.called)

    def test_telematics_reviewer_topic_cached(self):
        """ Check that a if a value is already present it does not ask the remote for it """
        expected = 'test_telematics_reviewer_topic_cached'
        handler = mock.create_autospec(GerritCommand)

        # Action
        reviewer = TelematicsReviewer(handler, self.change_id)
        reviewer._topic = expected  # pylint: disable=protected-access

        # Action
        self.assertEqual(expected, reviewer.topic)
        self.assertFalse(handler.get_topic.called)

    def test_telematics_reviewer_set_topic(self):
        """ Verify that the topic is propagated to the remote """
        # Prepare base object
        handler = mock.create_autospec(GerritCommand)
        handler.query_changes.return_value = [self.change_telematics_master]
        revision_id = self.change_telematics_master.current_revision

        # Prepare scenario
        topic = 'new_topic'
        handler.set_topic.return_value = topic

        # Action
        reviewer = TelematicsReviewer(handler, self.change_id, revision_id=revision_id)
        reviewer.topic = topic

        # The callback was invoked and the topic was set in the object
        self.assertTrue(handler.set_topic.called)
        self.assertEqual(topic, reviewer.topic)

    def test_telematics_reviewer_set_topic_forbidden(self):
        """ When a http error FORBIDDEN is received do not fail the execution """
        # Prepare base object
        handler = mock.create_autospec(GerritCommand)
        handler.query_changes.return_value = [self.change_telematics_master]
        revision_id = self.change_telematics_master.current_revision

        # Prepare scenario
        topic = 'new_topic'
        handler.set_topic.side_effect = HTTPError('a.com', FORBIDDEN, 'Request forbidden', {}, None)

        # Action
        reviewer = TelematicsReviewer(handler, self.change_id, revision_id=revision_id)
        reviewer.topic = topic

        # The callback was invoked and the topic was set in the object
        self.assertTrue(handler.set_topic.called)
        self.assertNotEqual(topic, reviewer.topic)

    def test_telematics_reviewer_set_topic_exception(self):
        """ When a http error (not Forbidden) received fail the execution """
        # Prepare base object
        handler = mock.create_autospec(GerritCommand)
        handler.query_changes.return_value = [self.change_telematics_master]
        revision_id = self.change_telematics_master.current_revision

        # Prepare scenario
        topic = 'new_topic'
        handler.set_topic.side_effect = HTTPError('a.com', BAD_REQUEST, 'Bad Request', {}, None)

        # Action
        reviewer = TelematicsReviewer(handler, self.change_id, revision_id=revision_id)
        with self.assertRaises(HTTPError):
            reviewer.topic = topic

    def test_telematics_reviewer_set_topic_exception_remote_disconnected(self):
        """ When a RemoteDisconnected error is received do not fail the execution """
        # Prepare base object
        handler = mock.create_autospec(GerritCommand)
        handler.query_changes.return_value = [self.change_telematics_master]
        revision_id = self.change_telematics_master.current_revision

        # Prepare scenario
        topic = 'new_topic'
        handler.set_topic.side_effect = RemoteDisconnected("Remote end closed connection without")

        # Action
        reviewer = TelematicsReviewer(handler, self.change_id, revision_id=revision_id)
        reviewer.topic = topic

    def test_telematics_reviewer_hashtags(self):
        """ Check that if not value is set we ask the remote for it """

        handler = mock.create_autospec(GerritCommand)
        handler.query_changes.return_value = [self.change_telematics_master]
        expected = ['hashtag1']
        handler.get_hashtags.side_effect = [expected, r'']
        revision_id = self.change_telematics_master.current_revision

        # Action
        reviewer = TelematicsReviewer(handler, self.change_id, revision_id=revision_id)

        # Action
        self.assertEqual(expected, reviewer.hashtags)
        self.assertTrue(handler.get_hashtags.called)

    def test_telematics_reviewer_hashtags_cached(self):
        """ Check that a if a value is already present it does not ask the remote for it """
        expected = ['hashtag1']
        handler = mock.create_autospec(GerritCommand)

        # Action
        reviewer = TelematicsReviewer(handler, self.change_id)
        reviewer._hashtags = expected   # pylint: disable=protected-access

        # Action
        self.assertEqual(expected, reviewer.hashtags)
        self.assertFalse(handler.get_hashtags.called)

    def test_telematics_reviewer_commit_msg_cached(self):
        """ Check a default value for commit_msg is retrieved if cached """
        expected = 'commit_msg'
        handler = mock.create_autospec(GerritCommand)

        # Action
        reviewer = TelematicsReviewer(handler, self.change_id)
        reviewer._commit_msg = expected     # pylint: disable=protected-access

        # Action
        self.assertEqual(expected, reviewer.commit_msg)
        self.assertFalse(handler.get_content.called)

    def test_telematics_reviewer_ticket_list_cached(self):
        """ Check a default value for ticket_list is retrieved if cached """
        expected = ['ticket_list']

        # Action
        reviewer = TelematicsReviewer(self.handler, self.change_id)
        reviewer._ticket_list = expected    # pylint: disable=protected-access

        # Action
        with mock.patch('cmlib.review.telematics_review.get_ticket_list_from_commit_msg') as mock_g:
            mock_g.return_value = ['TP']
            ticket_list = reviewer.ticket_list

        self.assertEqual(expected, ticket_list)
        self.assertFalse(mock_g.called)

    def test_telematics_reviewer_denied_copyright_cached(self):
        """ Check a default value for ticket_list is retrieved if cached """
        expected = ['foo.c']
        handler = mock.create_autospec(GerritCommand)

        # Action
        reviewer = TelematicsReviewer(handler, self.change_id)
        reviewer._denied_copyright = expected   # pylint: disable=protected-access

        self.assertEqual(expected, reviewer.denied_copyright)
        self.assertFalse(handler.list_files.called)

    def test_set_review(self):
        """ Verify the set_review calls the remote system """
        handler = mock.create_autospec(GerritCommand)
        handler.query_changes.return_value = [self.change_telematics_master]
        handler.set_review.return_value = ReviewResult()
        revision_id = self.change_telematics_master.current_revision

        # Action
        reviewer = TelematicsReviewer(handler, self.change_id, revision_id=revision_id)
        reviewer.set_review()

        # The remote should be contacted
        self.assertTrue(handler.set_review.called)


if __name__ == '__main__':  # pragma: no cover
    unittest.main()
