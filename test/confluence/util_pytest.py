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
# * Filename:   confluence/util_pytest.py
# *
# *
# * Description:
# *
# *****************************************************************************
"""
import re
import unittest
from unittest import mock, TestCase, main

from cmlib.confluence import ConfluencePageNotFound, ParentParadoxException
from cmlib.confluence.query import Query
from cmlib.confluence.util import filter_jenkins_jobs, get_branch_reference, is_covered, \
    is_new_content, create_page, write_confluence, create_attachment_binary
from cmlib.confluence.util import notify_updates, submit_manifests
from cmlib.util.util import jenkins_host


class FilterJenkinsJobsTestCase(TestCase):
    """  Test Cases for filter_jenkins_jobs """

    def setUp(self):
        """ Initialization for the Jenkins handlers """
        self.jenkins_query = mock.Mock()

        # initialize
        self.jenkins_query.job_map = {
            "HTP-APP-IMX8-3Y-BUILD": [
                {
                    "_class": "org.jenkinsci.plugins.workflow.job.WorkflowJob",
                    "name": "HTP-APP-IMX8-3Y-BUILD",
                    "url": "https://{}/job/HTP-APP-IMX8-3Y-BUILD/".format(jenkins_host),
                    "color": "yellow"
                }
            ],
            "HTP-APP-IMX8-3Y-WEEKLY": [
                {
                    "_class": "org.jenkinsci.plugins.workflow.job.WorkflowJob",
                    "name": "HTP-APP-IMX8-3Y-WEEKLY",
                    "url": "https://{}/job/HTP-APP-IMX8-3Y-WEEKLY/".format(jenkins_host),
                    "color": "green"
                }
            ],
            "HTP-APP-IMX8-SA515M-3Y-BUILD": [
                {
                    "_class": "org.jenkinsci.plugins.workflow.job.WorkflowJob",
                    "name": "HTP-APP-IMX8-SA515M-3Y-BUILD",
                    "url": "https://{}/job/HTP-APP-IMX8-SA515M-3Y-BUILD/".format(jenkins_host),
                    "color": "disabled"
                }
            ],
        }

    def test_filter_jenkins_jobs(self):
        """ Check default behaviour """
        pattern = re.compile(r'^.*BUILD$')
        filtered_jobs = filter_jenkins_jobs(self.jenkins_query, [], pattern)

        # A list is returned
        self.assertIsInstance(filtered_jobs, list)

        # Check that the pattern is accepted
        self.assertIn('HTP-APP-IMX8-3Y-BUILD', filtered_jobs)

        # Check that the pattern not accepted
        self.assertNotIn('HTP-APP-IMX8-3Y-WEEKLY', filtered_jobs)

    def test_filter_jenkins_jobs_include_disabled(self):
        """ Check disabled projects are added """
        pattern = re.compile(r'^.*BUILD$')
        filtered_jobs = filter_jenkins_jobs(self.jenkins_query, [], pattern)
        filtered_jobs_with_disabled = filter_jenkins_jobs(self.jenkins_query, [], pattern, True)

        # lengths need to be different if one disabled is present
        self.assertNotEqual(len(filtered_jobs), len(filtered_jobs_with_disabled))


class GetBranchReference(TestCase):
    """  Test Cases for get_branch_reference """

    def test_get_branch_reference_branch(self):
        """ Check for a non hashed reference """
        reference = "test"
        self.assertEqual("origin/" + reference, get_branch_reference(reference))

    def test_get_branch_reference_hash(self):
        """ Check for a hashed reference """
        reference = 'da39a3ee5e6b4b0d3255bfef95601890afd80709'
        self.assertEqual(reference, get_branch_reference(reference))


class NotifyUpdatesTestCase(TestCase):
    """ Test Cases for notify_updates """

    def setUp(self):
        self.send_to = "Cosme.Fulanito"

    def test_notify_updates(self):
        """ Check null is passed for both arguments """
        with self.assertRaises(AttributeError):
            notify_updates(None, None)

    def test_notify_updates_no_updates(self):
        """ Check that Nothing is returned when no updates are available """
        unmatched_projects = [dict(), {"otp-1.y": dict()}]
        for unmatched_project in unmatched_projects:
            with self.subTest(index=unmatched_project):
                self.assertIsNone(notify_updates(unmatched_project, self.send_to))

    def test_notify_updates_missing(self):
        """ Check when a [MISSING] revision is sent """
        unmatched_projects = {
            "otp-sa415m-r000651.1-3.y": {
                "p1/package/qualcomm/qcom-sa415m-le-1-7": {
                    "manifest": "r000651.1-aop_cas",
                    "jenkins": "[MISSING]",
                    "release": "otp-sa415m-r000651.1-3.y",
                    "status": "[MISSING]"
                }
            },
        }

        with mock.patch('cmlib.confluence.util.ReportNotification') as mock_report_notification:
            mock_instance = mock.MagicMock()
            mock_instance.send.return_value = None
            mock_report_notification.return_value = mock_instance

            notify_updates(unmatched_projects, self.send_to)

            # Verify the sent() method was hit
            self.assertTrue(mock_instance.send.called)


class SubmitManifestsTestCase(TestCase):
    """ Test cases for submit_manifests """

    def test_submit_manifests(self):
        """ Check for None calls """
        with self.assertRaises(AttributeError):
            submit_manifests(None, None, None, None)

    def test_submit_manifests_covered(self):
        """ Check for a covered project in surrounded parenthesis """

        tested_release = 'otp-host-3.y'
        tested_project = 'p1/project/otp/platform-scripts'
        tested_revision = '99bf4680d2b27c172604595d662b9f456ab0af90'

        # 1st argument
        unmatched_projects = {
            tested_release: {
                tested_project: {
                    "manifest": tested_revision,
                    "jenkins": "[MISSING]",
                    "release": "otp-host-3.y",
                    "status": "[MISSING]"
                },
            },
        }

        # 2nd argument
        job_config_project_mock = mock.MagicMock()
        job_config_branches_mock = mock.Mock()
        job_config_branches_mock.revisions = ['(99bf4680d2b27)']
        job_config_project_mock.projects = {tested_project: job_config_branches_mock}
        jenkins_job_projects = {tested_release: job_config_project_mock}

        # 3rd argument
        project_mock = mock.MagicMock()
        project_mock.name = tested_project
        project_mock.revision = tested_revision

        manifest_mock = mock.MagicMock()
        manifest_mock.branch = tested_release
        manifest_mock.name = 'p1/project/otp/manifest'
        manifest_mock.projects = {tested_project: [project_mock]}

        manifests = {tested_release: manifest_mock}

        # 4th argument
        jenkins_job_def = mock.MagicMock()

        with mock.patch('cmlib.confluence.util.submit_single_manifest') as submit_mock:
            submit_manifests(unmatched_projects, jenkins_job_projects, manifests, jenkins_job_def)

        # Only check the upload happened
        self.assertTrue(submit_mock.called)


class IsCoveredTestCase(TestCase):
    """ Test Cases for is_covered """

    def setUp(self) -> None:
        self.covered_projects = {
            'p1/project/otp/main': ['mdm9x28', 'mdm9x50']
        }

    def test_is_covered(self):
        """ Check for full match """
        project_key = 'p1/project/otp/main'
        project_branch = 'mdm9x28'

        self.assertTrue(is_covered(project_key, project_branch, self.covered_projects))

    def test_is_partial_covered(self):
        """ Check for partial match """
        project_key = 'p1/project/otp/main'
        project_branch = 'sa415m'

        self.assertFalse(is_covered(project_key, project_branch, self.covered_projects))

    def test_is_not_covered(self):
        """ Check for no match """
        project_key = 'p1/project/vivace/specs'
        project_branch = 'sa415m'

        self.assertFalse(is_covered(project_key, project_branch, self.covered_projects))


class IsNewContentTestCase(TestCase):
    """ Test cases for is_new_content """

    def setUp(self) -> None:
        """ Prepare area"""
        self.hexdigest = 'da39a3ee5e6b4b0d3255bfef95601890afd80709'

    def test_is_new_content(self):
        """ Check default behaviour """
        content = ''
        self.assertFalse(is_new_content(content, content))

    def test_is_new_content_changes(self):
        """ Send the same string and detect no changes """
        content = 'New page'
        self.assertTrue(is_new_content(content, content + '1'))

    def test_is_new_content_changes_macro(self):
        """ Change that macros are ignored """
        content = r'A ac:macro-id="{}"'.format(self.hexdigest)
        content_new = r'B ac:macro-id="{}"'.format(reversed(self.hexdigest))
        self.assertTrue(is_new_content(content, content_new))

    def test_is_new_content_no_changes_macro(self):
        """ Change that macros are ignored """
        content = r'ac:macro-id="{}"'.format(self.hexdigest)
        content_new = r'ac:macro-id="{}"'.format(reversed(self.hexdigest))
        self.assertFalse(is_new_content(content, content_new))

    def test_is_new_content_no_changes(self):
        """ Send the same string and detect no changes """
        content = 'New page'
        self.assertFalse(is_new_content(content, content))


class CreatePageTestCase(TestCase):
    """ Test cases for create_page """

    def test_create_page_max_retries(self):
        """ Check that whenever the max tries are reached we get an exception """

        handler = mock.create_autospec(Query)
        page_name = parent_page = 'Test'

        # Prepare scenario
        results_mock = mock.MagicMock()
        results_mock.results = []

        search_mock = mock.MagicMock()
        search_mock.return_value = results_mock

        create_child_page_mock = mock.MagicMock()
        create_child_page_mock.return_value = None

        # Assign callers
        handler.search = search_mock
        handler.create_child_page = create_child_page_mock

        # Action!
        with self.assertRaises(ConfluencePageNotFound):

            # To avoid further calls
            with mock.patch('cmlib.confluence.util.resolve_parent_page') as resolve_mock:
                resolve_mock.return_value = '1'

                # To skip the delays
                with mock.patch('time.sleep'):
                    create_page(handler, page_name, parent_page)

        # Check that the search was called at least once
        search_mock.assert_called_with(limit=1, title=page_name, content='page')


class WriteConfluenceTestCase(TestCase):
    """ Test Cases for write_confluence """

    def test_write_confluence_paradox_page(self):
        """ A page cannot be its own parent """
        title = parent_page = html_content = 'Dummy'
        with self.assertRaises(ParentParadoxException):
            write_confluence(title, html_content, parent_page)


class CreateAttachmentTestCase(unittest.TestCase):
    """ Test Cases for create_attachment """

    def test_create_attachment_binary(self):
        """ Verify that get_attachment_url is called """
        handler = mock.create_autospec(Query)
        page_id = '104426375'
        attachment_name = 'image.png'

        # Action
        create_attachment_binary(handler, page_id, attachment_name)

        self.assertTrue(handler.get_attachment_url.called)


if __name__ == '__main__':  # pragma: no cover
    main()
