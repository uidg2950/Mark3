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
# * Filename:     klocwork/util_pytest.py
# *
# * Description:
# *
# *****************************************************************************
"""
import unittest
from unittest import mock

from cmlib.kw.util import translate_server


class TranslateServerTestCase(unittest.TestCase):
    """ Test Cases for translate_server """

    def setUp(self) -> None:
        self.fqdn = 'dpas007x.qh.us.conti.de'
        self.host = 'kw-vni-otp.contiwan.com'
        self.server = '{}:8092'.format(self.host)

    def test_translate_server(self):
        """ Verify that None are not returned """
        host, port = translate_server(self.server)

        self.assertIsNotNone(host)
        self.assertIsNotNone(port)

    @mock.patch('os.name', 'posix')
    @mock.patch('cmlib.kw.util.run_thread')
    def test_translate_server_posix(self, run_thread_mock):
        """ Verify output from posix """
        run_thread_mock.return_value = [
            '10.198.129.216  {fqdn} {host}'.format(fqdn=self.fqdn, host=self.host)
        ]
        # Action
        host, port = translate_server(self.server)

        # Verify that the name can be translated
        self.assertEqual(host, self.fqdn)


if __name__ == '__main__':  # pragma: no cover
    unittest.main()
