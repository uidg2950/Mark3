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
# * Filename:     util/rn_utils/parse_change_log_pytest.py
# *
# * Description:    Test cases for parse_change_log
# *
# *****************************************************************************
"""
from unittest import main, TestCase, mock

from cmlib.util.rn_utils import parse_change_log

CHANGE_LOG_SINGLE_ENTRY_OTP = '''Change log since {}  Fri Jul  2 05:57:05 UTC 2021
================================================================================
Repo: p1/package/conti/conti-hal-plugins-qcom

commit 4f0009ebd80917a2f7036c0bed882ba3d3987501
Author: Joe Doe <Joe.Doe@continental-corporation.com>
Date:   Tue May 25 12:35:02 2021 +0300

    TP-1234: Improve fix status calculation for qmi plugin SA515M

    Change-Id: I6640193b51aa1cb5ea8ae5bc1d3d5f3a1a496e16
'''

CHANGE_LOG_SINGLE_ENTRY_TVIP = '''Change log since {} till {}  2021-06-24 09:54:31
================================================================================
Repo: conti/conti-tvip-microsar

commit 99a4ed9987ca06ecda29de5d44c148c3ae553fbf
Author: Joe Doe <Joe.Doe@continental-corporation.com>
Date:   Tue May 25 10:16:11 2021 +0200

    TP-43210: Updating Power Manager DNO test suite

    Adding periodic modem reset feature tests

    Change-Id: I9e9b8f79e82f6a595a2f2e095af131c3578f18c1
'''


class ParseChangeLogTestCase(TestCase):
    """ Test cases for parse_change_log """

    def setUp(self) -> None:
        self.change_log_path = 'change-log.txt'
        self.baseline = 'otp-imx8-3.0.0.0'

    def test_parse_change_log_single_entry_otp(self):
        """ Verify that one entry in the change-log.txt returns a list of one element """
        change_log_content = CHANGE_LOG_SINGLE_ENTRY_OTP.format(self.baseline)

        with mock.patch('cmlib.util.rn_utils.get_change_log') as get_change_log_mock:
            get_change_log_mock.return_value = change_log_content
            change_log_list = parse_change_log(self.change_log_path, self.baseline)

        # We need to retrieve results
        self.assertTrue(get_change_log_mock.called)

        # It should be an emtpy list
        self.assertIsInstance(change_log_list, list)
        self.assertEqual(1, len(change_log_list))

        # Verify all the fields were fulfil
        self.assertTrue(all(entry) for entry in change_log_list)

    def test_parse_change_log_single_entry_tvip(self):
        """ Verify that one entry in the change-log.txt returns a list of one element """
        baseline1, baseline2 = 'TVIP_IMXM4_XL_V03.1.1.45 ', 'TVIP_IMXM4_XL_V03.1.1.45-5-g99a4ed99'
        change_log_content = CHANGE_LOG_SINGLE_ENTRY_TVIP.format(baseline1, baseline2)

        with mock.patch('cmlib.util.rn_utils.get_change_log') as get_change_log_mock:
            get_change_log_mock.return_value = change_log_content
            change_log_list = parse_change_log(self.change_log_path, baseline2)

        # We need to retrieve results
        self.assertTrue(get_change_log_mock.called)

        # It should be an emtpy list
        self.assertIsInstance(change_log_list, list)
        self.assertEqual(1, len(change_log_list))

        # Verify all the fields were fulfil
        self.assertTrue(all(entry) for entry in change_log_list)


if __name__ == '__main__':  # pragma: no cover
    main()
