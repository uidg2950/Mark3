#!/usr/bin/python
"""
# **************************************************************************************************
# *
# * (c) 2021 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     manifest_matrix/util_pytest.py
# *
# * Description:
# *     Contains helper functions to parse and analyse the Confluence for Manifest Matrix
# *
# **************************************************************************************************
"""
import unittest
from unittest import mock

from cmlib.confluence.manifest_matrix.util import create_attachment, upload_attachment
from cmlib.confluence.manifest_matrix.util import map_project_to_release
from cmlib.confluence.query import Query
from cmlib.jenkins.job_config import JobConfigProject, JenkinsJobConfig
from cmlib.jenkins.job_config_branch import JobConfigBranches
from cmlib.repo.manifest import Manifest
from cmlib.repo.project import Project


class CreateAttachmentTestCase(unittest.TestCase):
    """ Test Cases for create_attachment """

    def test_create_attachment(self):
        """ Verify that get_attachment_url is called """
        handler = mock.create_autospec(Query)
        page_id = '104426375'

        # Action
        create_attachment(handler, page_id)

        self.assertTrue(handler.get_attachment_url.called)


class UploadAttachmentTestCase(unittest.TestCase):
    """ Test Cases for upload_attachment """

    def test_upload_attachment(self):
        """ Verify that the attachment gets updated """
        handler = mock.create_autospec(Query)
        page_id = '220794068'
        attachment_id = '270266607'
        attachment = JobConfigProject()

        upload_attachment(handler, page_id, attachment_id, attachment)

        # Check that the handler does the magic
        self.assertTrue(handler.update_attachment.called)


class MapProjectToReleaseTestCase(unittest.TestCase):
    """ Test Cases for map_project_to_release """

    def setUp(self) -> None:
        """ Re-usable attributes """
        self.tested_project = 'p1/package/conti/conti-fs'
        self.nonexistent_project = 'dummy'

        entry_mock = mock.create_autospec(Project)
        entry_mock.revision = 'otp-3.y'
        hash_entry_mock = mock.create_autospec(Project)
        hash_entry_mock.revision = '5bf3df4667154f6991c7b5d31d515daa519785ce'
        entries_mock = [entry_mock, hash_entry_mock]
        manifest_mock = mock.create_autospec(Manifest)

        manifest_mock.projects = {
            self.tested_project: entries_mock,
            self.nonexistent_project: entries_mock,

        }

        self.manifest_dic = {
            'otp-imx8-3.y': manifest_mock
        }

    def test_map_project_to_release(self):
        """ Check for empty lists """
        # 1st Argument
        jenkins_job_config = mock.create_autospec(JenkinsJobConfig)
        jenkins_job_config.projects = dict()
        spread_hooks_config = {'otp-3.y': jenkins_job_config}
        # 2nd Argument
        manifest_dic = dict()

        # Action
        used_in_release_map = map_project_to_release(spread_hooks_config, manifest_dic)

        # Expect for emtpy results
        self.assertDictEqual(used_in_release_map, dict())

    def test_map_project_to_release_one_project(self):
        """ Check for a single entry to be matter to a release """
        jenkins_job_config_mock = mock.create_autospec(JenkinsJobConfig)
        job_config_branches_mock = mock.create_autospec(JobConfigBranches)
        job_config_branches_mock.revisions = ['otp-3.y']
        jenkins_job_config_mock.projects = {self.tested_project: job_config_branches_mock}
        spread_hooks_config = {'otp-imx8-3.y': jenkins_job_config_mock}

        # Action
        used_in_release_map = map_project_to_release(spread_hooks_config, self.manifest_dic)

        # One entry should be recorded
        self.assertEqual(len(used_in_release_map), 1)

        # The tested_project should be listed
        self.assertIn(self.tested_project, used_in_release_map)

        # One revisions should be listed
        self.assertEqual(len(used_in_release_map[self.tested_project]), 1)

    def test_map_project_to_release_multiple_project_single_revision(self):
        """ Check for a single entry to be matter to a release with no duplicates """
        jenkins_job_config_mock = mock.create_autospec(JenkinsJobConfig)
        job_config_branches_mock = mock.create_autospec(JobConfigBranches)
        job_config_branches_mock.revisions = ['otp-3.y']
        jenkins_job_config_mock.projects = {self.tested_project: job_config_branches_mock}

        spread_hooks_config = {
            'otp-imx8-3.y': jenkins_job_config_mock,
            'otp-s415m-3.y': jenkins_job_config_mock,
        }

        # Action
        used_in_release_map = map_project_to_release(spread_hooks_config, self.manifest_dic)

        # One entry should be recorded
        self.assertEqual(len(used_in_release_map), 1)

        # The tested_project should be listed
        self.assertIn(self.tested_project, used_in_release_map)

        # Two revisions should be listed
        self.assertEqual(len(used_in_release_map[self.tested_project]), 1)

    def test_map_project_to_release_multiple_project_revisions(self):
        """ Check for a single project to be mapped to two releases """
        jenkins_job_config_mock = mock.create_autospec(JenkinsJobConfig)
        job_config_branches_mock = mock.create_autospec(JobConfigBranches)
        job_config_branches_mock.revisions = ['otp-3.y']
        jenkins_job_config_mock.projects = {
            self.tested_project: job_config_branches_mock
        }

        jenkins_job_config_sa415m_mock = mock.create_autospec(JenkinsJobConfig)
        job_config_branches_sa415m_mock = mock.create_autospec(JobConfigBranches)
        job_config_branches_sa415m_mock.revisions = ['otp-sa415m-3.y']
        jenkins_job_config_sa415m_mock.projects = {
            self.tested_project: job_config_branches_sa415m_mock
        }

        spread_hooks_config = {
            'otp-imx8-3.y': jenkins_job_config_mock,
            'otp-s415m-3.y': jenkins_job_config_sa415m_mock,
        }

        # Action
        used_in_release_map = map_project_to_release(spread_hooks_config, self.manifest_dic)

        # One entry should be recorded
        self.assertEqual(len(used_in_release_map), 1)

        # The tested_project should be listed
        self.assertIn(self.tested_project, used_in_release_map)

        # Two revisions should be listed
        self.assertEqual(len(used_in_release_map[self.tested_project]), 2)


if __name__ == '__main__':  # pragma: no cover
    unittest.main()
