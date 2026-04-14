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
# * Filename:     review/util_pytest.py
# *
# * Description:    Unit Test for functions contained at cmlib.review.util
# *
# *****************************************************************************
"""
import re
import unittest
from unittest import mock

from test.jenkins import EMPTY_ANSWER
from cmlib.gerrit.labels import LabelVerified
from cmlib.django.revisions import Project
from cmlib.jenkins.query import JenkinsAPI
from cmlib.review.util import check_shebang, parse_build_flags, HEADLINE
from cmlib.review.util import remove_unused_lines
from cmlib.review.util import get_score, get_final_verdict
from cmlib.util.util import jenkins_host
from gerrit_add_reviewers import LANGUAGES


class GetScorePythonTestCase(unittest.TestCase):
    """ Test entries for get_score """

    def setUp(self) -> None:
        self.code_type = 'python'

    def test_get_score_python_neutral_passed_tests(self):
        """ Test a neutral, python with passed tests"""
        delta = 0
        test_verdict = 'pass'
        score = get_score(delta, test_verdict, self.code_type, LANGUAGES)
        self.assertEqual(score, LabelVerified.VERIFIED)

    def test_get_score_python_positive_passed_tests(self):
        """ Test a neutral, python with passed tests"""
        delta = 0.1
        test_verdict = 'pass'
        score = get_score(delta, test_verdict, self.code_type, LANGUAGES)
        self.assertEqual(score, LabelVerified.VERIFIED)

    def test_get_score_python_negative_passed_tests(self):
        """ Test a neutral, python with passed tests"""
        delta = -0.1
        test_verdict = 'pass'
        score = get_score(delta, test_verdict, self.code_type, LANGUAGES)
        self.assertEqual(score, LabelVerified.FAILS)

    def test_get_score_python_neutral_failed_tests(self):
        """ Test a neutral, python with passed tests"""
        delta = 0
        test_verdict = 'failed'

        score = get_score(delta, test_verdict, self.code_type, LANGUAGES)
        self.assertEqual(score, LabelVerified.FAILS)

    def test_get_score_python_positive_failed_tests(self):
        """ Test a neutral, python with passed tests"""
        delta = 0.1
        test_verdict = 'failed'
        score = get_score(delta, test_verdict, self.code_type, LANGUAGES)
        self.assertEqual(score, LabelVerified.FAILS)

    def test_get_score_python_negative_failed_tests(self):
        """ Test a neutral, python with passed tests"""
        delta = -0.1
        test_verdict = 'failed'
        score = get_score(delta, test_verdict, self.code_type, LANGUAGES)
        self.assertIs(score, LabelVerified.FAILS)


class GetScoreShellTestCase(unittest.TestCase):
    """ Test entries for get_score """
    def setUp(self) -> None:
        self.code_type = 'shell'
        self.test_verdict = None

    def test_get_score_shell_neutral(self):
        """ Check for a neutral delta """
        delta = 0
        score = get_score(delta, self.test_verdict, self.code_type, LANGUAGES)
        self.assertEqual(score, LabelVerified.VERIFIED)

    def test_get_score_shell_positive(self):
        """ Check for a finding introduced """
        delta = 1
        score = get_score(delta, self.test_verdict, self.code_type, LANGUAGES)
        self.assertEqual(score, LabelVerified.FAILS)

    def test_get_score_shell_negative(self):
        """ Check for a finding fixed """
        delta = -1
        score = get_score(delta, self.test_verdict, self.code_type, LANGUAGES)
        self.assertEqual(score, LabelVerified.VERIFIED)


class ParseBuildFlagsTestCase(unittest.TestCase):
    """ Unit tests for parse_build_flags """

    def test_parse_build_flags(self):
        """ Check for null values """
        with self.assertRaises(TypeError):
            parse_build_flags(None)

    def test_parse_build_flags_clobber(self):
        """ Check for build modifier clobber """
        flags_list = ['clobber']
        filtered_flags_list = parse_build_flags(flags_list)

        # Check that the clobber flag was accepted
        self.assertEqual(len(flags_list), len(filtered_flags_list))

        # Check that the returned value is BUILD_CLOBBER key
        for filtered_flag in filtered_flags_list:
            self.assertEqual('BUILD_CLOBBER=true', filtered_flag)

    def test_parse_build_flags_skip_clobber(self):
        """ Check for build modifier skip-clobber """
        flags_list = ['skip-clobber']
        filtered_flags_list = parse_build_flags(flags_list)

        # Check that the clobber flag was accepted
        self.assertEqual(len(flags_list), len(filtered_flags_list))

        # Check that the returned value is BUILD_CLOBBER key
        for filtered_flag in filtered_flags_list:
            self.assertEqual('BUILD_CLOBBER=skip', filtered_flag)

    def test_parse_build_flags_clobber_case_insensitive(self):
        """ Check for build modifier Clobber """
        flags_list = ['Clobber']
        filtered_flags_list = parse_build_flags(flags_list)

        # Check that the clobber flag was accepted
        self.assertEqual(len(flags_list), len(filtered_flags_list))

        # Check that the returned value is BUILD_CLOBBER key
        for filtered_flag in filtered_flags_list:
            self.assertEqual('BUILD_CLOBBER=true', filtered_flag)

    def test_parse_build_flags_skip_clobber_case_insensitive(self):
        """ Check for build modifier Skip-Clobber """
        flags_list = ['Skip-Clobber']
        filtered_flags_list = parse_build_flags(flags_list)

        # Check that the clobber flag was accepted
        self.assertEqual(len(flags_list), len(filtered_flags_list))

        # Check that the returned value is BUILD_CLOBBER key
        for filtered_flag in filtered_flags_list:
            self.assertEqual('BUILD_CLOBBER=skip', filtered_flag)

    def test_parse_build_flags_key_value(self):
        """ Check for key,value modifiers """
        flags_list = ['CAS_TARGET_HW=sa415m', 'OTP_HOST_VERSION=otp-host=1.50.0', 'CAS_RWFS=5']
        filtered_flags_list = parse_build_flags(flags_list)

        # Check that the clobber flag was accepted
        self.assertEqual(len(flags_list) + 1, len(filtered_flags_list))

    def test_parse_build_flags_key_value_case_sensitive(self):
        """ Check for key,value modifiers and its values are not changed during filtering """
        flags_list = ['CAS_TARGET_HW=sa415m', 'CAS_TARGET_HW=SA415M']
        filtered_flags_list = parse_build_flags(flags_list)

        # Any modifier adds a 'clobber' to the build
        flags_list.append('BUILD_CLOBBER=true')

        # Check that the string is not affected
        self.assertCountEqual(flags_list, filtered_flags_list)

    def test_parse_build_flags_rejected(self):
        """ Check for non accepted modifiers """
        flags_list = ['DOG', 'DOGE=']
        filtered_flags_list = parse_build_flags(flags_list)

        # Check that the clobber flag was accepted
        self.assertEqual(0, len(filtered_flags_list))

    def test_parse_build_flags_no_duplicated(self):
        """ Check for duplicated values not appearing twice """
        flags_list = ['clobber', 'clobber']
        filtered_flags_list = parse_build_flags(flags_list)

        # Check that the clobber flag was accepted only once
        self.assertEqual(1, len(filtered_flags_list))


class CheckShebangTestCase(unittest.TestCase):
    """ Unit tests for check_shebang """

    def test_check_shebangs(self):
        """ Check for known extensions shebangs to get added to LANGUAGES """
        filename = 'sopapa'
        shebangs_test = {
            'shell': ['#!/bin/bash', '#!/bin/sh'],
            'python': ['#!/usr/bin/python'],
            'groovy': ['#!/usr/bin/groovy'],
        }

        for language, shebangs in shebangs_test.items():
            count = len(LANGUAGES[language]['files'])
            for index, shebang in enumerate(shebangs):
                check_shebang(shebang, filename, LANGUAGES)
                with self.subTest(index='[{}] {}'.format(str(index), language)):
                    self.assertEqual(count + index + 1, len(LANGUAGES[language]['files']))


class GetFinalVerdict(unittest.TestCase):
    """ Unit tests for get_final_verdict """

    def test_get_final_verdict(self):
        """ Check default behaviour """
        message = HEADLINE
        resolution = 'Initial: 22 Final: 21 Delta: -1'
        verdict = 'PASSED'
        build_url = 'https://{}/job/HTP_SYSINT_REVIEWS/4014/'.format(jenkins_host)
        build_type = 'consoleFull'

        with mock.patch('cmlib.jenkins.query.JenkinsAPI._send_post') as send_post_mock:
            send_post_mock.return_value = EMPTY_ANSWER

            # Action!
            final_verdict = get_final_verdict(message, resolution, verdict, build_url, build_type)

            # Verify logs contain the url on it
            for log_entry in re.findall('Log:.*', final_verdict):
                entry, url = log_entry.split(':', maxsplit=1)
                with self.subTest(entry):
                    self.assertIn(build_url, url)

    @mock.patch.object(JenkinsAPI, 'get_file')
    def test_get_final_verdict_no_get_file(self, get_file_mock):
        """ Check when a link is not available """
        get_file_mock.return_value = None
        message = HEADLINE
        resolution = 'Initial: 22 Final: 21 Delta: -1'
        verdict = 'PASSED'
        build_url = 'https://{}/job/HTP_SYSINT_REVIEWS/4014/'.format(jenkins_host)
        build_type = 'consoleFull'

        with mock.patch('cmlib.jenkins.query.JenkinsAPI._send_post') as send_post_mock:
            send_post_mock.return_value = EMPTY_ANSWER

            # Action!
            final_verdict = get_final_verdict(message, resolution, verdict, build_url, build_type)

            # Verify logs contain the url on it
            for log_entry in re.findall('Log:.*', final_verdict):
                entry, url = log_entry.split(':', maxsplit=1)
                with self.subTest(entry):
                    self.assertIn(build_url, url)


class RemoveUnusedLinesTestCase(unittest.TestCase):
    """ Test Cases for remove_unused_lines """

    def setUp(self) -> None:
        """ Common parameters """
        self.project_mock = mock.create_autospec(Project)
        self.project_mock.revision = 'master'
        self.project_mock.releases = ['otp-imx8-3.y']

    def test_remove_unused_lines(self):
        """ Default case for an proper Project """
        # Action
        self.assertIsNotNone(remove_unused_lines(self.project_mock))

    def test_remove_unused_lines_fixed_hash(self):
        """ Default case for an proper Project """
        self.project_mock.revision = '8f06cb29107a21515ff5665c8a280f0f993d17f8'
        # Action
        self.assertIsNone(remove_unused_lines(self.project_mock))

    def test_remove_unused_lines_no_releases(self):
        """ Default case for an proper Project """
        self.project_mock.releases = []
        # Action
        self.assertIsNone(remove_unused_lines(self.project_mock))


if __name__ == '__main__':  # pragma: no cover
    unittest.main()
