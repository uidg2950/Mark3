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
# * Filename:     jenkins/query_pytest.py
# *
# * Description: Test cases for JenkinsAPI
# *
# *****************************************************************************
"""
from unittest import main, TestCase, mock

from test.jenkins import EMPTY_ANSWER
import filelock
from cmlib.jenkins.query import JenkinsAPI, is_folder
from cmlib.util.util import jenkins_host


class JenkinsAPITestCase(TestCase):
    """ Test for functions associated to JenkinsAPI """

    def test_jenkins_api_default(self):
        """ Check for the default instantiation """

        with mock.patch('cmlib.jenkins.query.JenkinsAPI._send_post') as send_post_mock:
            send_post_mock.return_value = EMPTY_ANSWER

            with JenkinsAPI() as jenkins_query:
                pass

        # Check that the values are initialized
        self.assertIsNotNone(jenkins_query.jenkins_host)
        self.assertIsNotNone(jenkins_query.jenkins_port)

    @mock.patch.object(JenkinsAPI, 'get_crumb')
    def test_jenkins_api_no_initialization(self, get_crumb_mock):
        """ Check for the default not instantiation """
        get_crumb_mock.return_value = ':'

        with mock.patch.object(JenkinsAPI, 'map_all_jobs') as map_all_jobs_mock:
            with JenkinsAPI(initialize=False):
                pass

        # mock_map_all_jobs should no be called as there's nothing to initialize
        self.assertFalse(map_all_jobs_mock.called)

    def test_jenkins_api_job_basename(self):
        """ Check for the default not instantiation when a job_name is given """
        job_name = 'HTP-APP-1Y-BUILD'

        with mock.patch('cmlib.jenkins.query.JenkinsAPI._send_post') as send_post_mock:
            send_post_mock.return_value = '''{{
                "_class":"com.cloudbees.hudson.plugins.folder.Folder",
                "jobs": [
                    {{
                        "_class":"org.jenkinsci.plugins.workflow.job.WorkflowJob",
                        "name":"{job}",
                        "url":"https://{jenkins_host}/job/Telematics/job/HTP-APP-1Y-BUILD/",
                        "color":"blue"}}
                ]
            }}'''.format(job=job_name, jenkins_host=jenkins_host)

            with mock.patch.object(JenkinsAPI, 'load_json_cache') as load_json_cache_mock:
                with mock.patch.object(JenkinsAPI, 'search_job_from_json', return_value=True):
                    with mock.patch.object(JenkinsAPI, 'map_all_jobs') as map_all_jobs_mock:
                        with JenkinsAPI(job_base_name=job_name):
                            pass

        # For this scenario we expect that the cache is pre-loaded from the remote system and
        # that the job is found. So the mapping for all the jobs should not be considered.
        self.assertTrue(load_json_cache_mock.called)
        self.assertFalse(map_all_jobs_mock.called)

    @mock.patch.object(JenkinsAPI, 'get_crumb')
    def test_jenkins_api_acquire_json_cache(self, get_crumb_mock):
        """ Check that a True value is returned when successfully copied the remote file """
        get_crumb_mock.return_value = ':'

        with mock.patch('os.path.exists') as exists_mock:
            exists_mock.return_value = True
            with mock.patch('shutil.copy2') as copy2_mock:
                copy2_mock.return_value = True
                with mock.patch.object(filelock, 'FileLock'):
                    with JenkinsAPI(initialize=False) as jenkins_query:
                        return_value = jenkins_query.acquire_json_cache()

        self.assertTrue(return_value)

    @mock.patch.object(JenkinsAPI, 'get_crumb')
    def test_jenkins_api_acquire_json_cache_timeout(self, get_crumb_mock):
        """ Check that a timeout lock even returns a False statement """
        lock_file = 'foo.bar'
        get_crumb_mock.return_value = ':'

        with mock.patch('os.path.exists') as exists_mock:
            exists_mock.return_value = True
            with mock.patch.object(filelock, 'FileLock') as file_lock_mock:
                file_lock_mock.side_effect = filelock.Timeout(lock_file)
                with JenkinsAPI(initialize=False) as jenkins_query:
                    return_value = jenkins_query.acquire_json_cache()

        self.assertFalse(return_value)

    @mock.patch.object(JenkinsAPI, 'get_crumb')
    def test_jenkins_api_acquire_json_cache_path_does_not_exist(self, get_crumb_mock):
        """ Check that a non-existent lock returns a False statement """
        get_crumb_mock.return_value = ':'

        with mock.patch('os.path.exists') as exists_mock:
            exists_mock.return_value = False
            with JenkinsAPI(initialize=False) as jenkins_query:
                return_value = jenkins_query.acquire_json_cache()

        self.assertFalse(return_value)


class IsFolderTestCase(TestCase):
    """ Test cases for is_folder """

    def is_folder(self):
        """ Check a folder is a folder """
        item = {
            'name': 'Telematics',
            '_class': 'com.cloudbees.hudson.plugins.folder.Folder',
            'url': 'https://{}/job/Telematics/'.format(jenkins_host)
        }
        self.assertTrue(is_folder(item))

    def is_folder_disabled(self):
        """ Check that a Disabled folder is excluded """
        item = {
            'name': 'Z_Disabled',
            '_class': 'com.cloudbees.hudson.plugins.folder.Folder',
            'url': 'https://{}/job/Z_Disabled/'.format(jenkins_host)
        }
        self.assertFalse(is_folder(item))

    def is_folder_job(self):
        """ A job should be False """
        item = {
            'name': 'HTP-APP-1Y-BUILD', 'color': 'aborted',
            '_class': 'org.jenkinsci.plugins.workflow.job.WorkflowJob',
            'url': 'https://{}/job/Telematics/job/HTP-APP-1Y-BUILD/'.format(jenkins_host)
        }
        self.assertFalse(item)


if __name__ == '__main__':  # pragma: no cover
    main()
