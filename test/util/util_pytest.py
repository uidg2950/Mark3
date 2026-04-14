#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2020-2025 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     util/util_pytest.py
# *
# * Description:
# *
# *****************************************************************************
"""
import os
import unittest
from unittest import mock

from cmlib.util.util import is_otp, sort_by_architecture
from cmlib.util.util import get_location_posix, get_location_nt


class IsOtpTestCase(unittest.TestCase):
    """ Test for functions associated to is_otp """

    def test_is_otp(self):
        """ Check for a neutral value in SCCD """
        branches = [
            'otp-1.13.y',
            'otp-1.30.2.y',
            'otp-1.5.2.y',
            'otp-1.7.y',
            'otp-1.y',
            'otp-framework-2.y',
            'otp-fs-1.y',
            'otp-imx8-3.y',
            'otp-imx8-4.14.98.2.0.0_ga-3.y',
            'otp-imx8-4.14.98.2.3.0-3.y',
            'otp-imx8-5.4.3-2.0.0-3.y',
            'otp-imx8-eap-3.y',
            'otp-imx8-include-3.y',
            'otp-imx8-mek-sa515m-3.y',
            'otp-imx8-phantom-gm-sa515m-3.y',
            'otp-imx8-sa515m-3.y',
            'otp-ipth-1.y',
            'otp-mdm9x28-2.50.2.y',
            'otp-mdm9x28-2.64.1.y',
            'otp-mdm9x28-ngecall-toyota-2.y',
            'otp-mdm9x28-ngecall-aivc-2.y',
            'otp-mdm9x28-2.y',
            'otp-mdm9x28-le-2-4-2.y',
            'otp-mdm9x28-le-2-4-2.34.y',
            'otp-mdm9x28-S260086-2.50.2.y',
            'otp-mdm9x28-aivc-2.y',
            'otp-mdm9x28-aivc-sop2-2.y',
            'otp-mdm9x28-ble-2.y',
            'otp-mdm9x28-envision-2.y',
            'otp-mdm9x28-hermes-2.y',
            'otp-mdm9x28-le201-2.y',
            'otp-mdm9x28-nadif-2.y',
            'otp-mdm9x28-openssl-2.y',
            'otp-mdm9x28-rc-2.y',
            'otp-mdm9x28-stable-2.y',
            'otp-mdm9x28-swl-feature-2.y',
            'otp-mdm9x50-2.46.4.y',
            'otp-mdm9x50-2.y',
            'otp-mdm9x50-le23-2.y',
            'otp-mdm9x50-openssl-2.y',
            'otp-mdm9x50-r10071.2-2.y',
            'otp-mdm9x50-sop-2.y',
            'otp-mdm9x50-sop1-2.y',
            'otp-mdm9x50-sop2-2.y',
            'otp-mdm9x50-swl-feature-2.y',
            'otp-pc-1.y',
            'otp-rb-1.y',
            'otp-sa415m-2.y',
            'otp-sa415m-3.1.5.y',
            'otp-sa415m-3.y',
            'otp-sa415m-sop-3.y',
            'otp-sa415m-sop2-3.y',
            'otp-sa415m-sop3-3.y',
            'otp-sa415m-sop4-3.y',
            'otp-sa415m-eavb-3.y',
            'otp-sa415m-include-3.y',
            'otp-sa515m-3.y',
            'otp-sa515m-include-3.y',
            'otp-sa515m-le-2-1-3.y',
            'otp-sa515m-le-2-1-sop-3.y',
            'otp-sa515m-le-2-1-sop2-3.y',
            'otp-sa515m-le-2-1-sop3-3.y',
            'otp-sa515m-le-2-1-sop4-3.y',
            'otp-sa515m-le-2-1-sop5-3.y',
            'otp-sa515m-thick-3.1.4.y',
            'otp-sa515m-thick-3.y',
            'otp-sa515m-thick-telux-3.y',
            'otp-sa515m-thick_tp50805-3.y',
        ]

        for branch in branches:
            with self.subTest(branch):
                self.assertTrue(is_otp(branch))

    def test_is_not_otp(self):
        """ Check for a neutral value in SCCD """
        branches = [
            'otp-2.y',
            'otp-conmod-3.y',
            'otp-mdm9x40-2.y',
            'otp-mdm9x40-evb-1.y',
            'otp-mdm9x40-evb-2.y',
            'otp-pc-2.y',
            'otp-pilot-imx8-3.y',
            'otp-pilot-imx8-sa515m-3.y',
            'otp-pilot-sa415m-3.y',
            'otp-pilot-sa515m-3.y',
            'otp-sandbox-mdm9x28-2.y',
            'otp-sdx24-2.y',
        ]

        for branch in branches:
            with self.subTest(branch):
                self.assertFalse(is_otp(branch))


class SortByArchitectureTestCase(unittest.TestCase):
    """ Test Cases for sort_by_architecture """

    def test_sort_by_architecture(self):
        """ Check for None """
        with self.assertRaises(AttributeError):
            sort_by_architecture(None)

    def test_sort_by_architecture_actual_vs_expected(self):
        """ Check the last digit is returned """
        tests = [
            ('', ''),
            ('otp-1.y', '1.y'),
            ('otp-sa515m-thick-3.y', '3.y'),
            ('otp-mdm9x28-S260086-2.50.2.y', '2.50.2.y'),
        ]
        for data, expected in tests:
            actual = sort_by_architecture(data)
            with self.subTest(data):
                self.assertEqual(actual, expected)


class GetLocationPosixTestCase(unittest.TestCase):
    """ Test Cases for get_location_posix """

    def test_get_location_posix_default(self):
        """ Check for default value always triggered """
        with mock.patch("socket.gethostname", return_value=""):
            location = get_location_posix()

        self.assertIsNotNone(location)

    def test_get_location_posix_unknown(self):
        """ Check for default value always triggered """
        with mock.patch("socket.gethostname",
                        return_value="hq00380vmx.qh.us.int.automotive-wan.com"):
            location = get_location_posix()

        self.assertEqual('dpk', location)

    def test_get_location_posix_dpk(self):
        """ Check for default value always triggered """
        expected = 'dpk'
        with mock.patch("socket.gethostname",
                        return_value="qh00381vmx.qh.us.int.automotive-wan.com"):
            location = get_location_posix()

        self.assertEqual(expected, location)

    def test_get_location_posix_zu(self):
        """ Check for default value always triggered """
        expected = 'zu'
        with mock.patch("socket.gethostname", return_value="ZUL9180W"):
            location = get_location_posix()

        self.assertEqual(expected, location)


class GetLocationNtTestCase(unittest.TestCase):
    """ Test Cases for get_location_posix """

    def test_get_location_nt_default(self):
        """ Check for default value always triggered """
        location = get_location_nt()

        self.assertIsNotNone(location)

    def test_get_location_nt_unknown(self):
        """ Check for default value always triggered """
        with mock.patch.dict('os.environ', {"LOGONSERVER": r'\\A201C2SQ'}):
            location = get_location_nt()

        self.assertNotEqual('fr', location)

    def test_get_location_nt_dpk(self):
        """ Check for default value always triggered """
        expected = 'dpk'
        with mock.patch.dict('os.environ', {"LOGONSERVER": r'\\QS2C102A'}):
            location = get_location_nt()

        self.assertEqual(expected, location)

    def test_get_location_nt_zu(self):
        """ Check for default value always triggered """
        expected = 'zu'
        with mock.patch.dict('os.environ', {"LOGONSERVER": r'\\ZUL9180W'}):
            location = get_location_nt()

        self.assertEqual(expected, location)


if __name__ == '__main__':  # pragma: no cover
    unittest.main()
