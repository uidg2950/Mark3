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
# * Filename:     kw/query_pytest.py
# *
# * Description: Test cases for KlocworkQuery
# *
# *****************************************************************************
"""
import getpass
import unittest
from unittest import mock
from unittest.mock import mock_open

from cmlib.kw.query import KlocworkQuery, TokenNotFoundError
from cmlib.util.util import KLOCWORK_SERVER


class KlocworkQueryTestCase(unittest.TestCase):
    """ Test for functions associated to KlocworkQuery"""

    @mock.patch.object(KlocworkQuery, 'get_token')
    @mock.patch.object(KlocworkQuery, 'get_projects')
    def test_klocwork_query_default(self, get_token_mock, get_projects_mock):
        """ Check for the default instantiation """
        default_project_queries_count = 2   # C & C++, MISRA

        get_token_mock.return_value = ''
        get_projects_mock.return_value = [mock.MagicMock(id='otp', name='otp')]
        with KlocworkQuery('FOO') as query:
            self.assertEqual(len(query.project_queries), default_project_queries_count)

    @mock.patch('os.path.exists')
    @mock.patch.object(KlocworkQuery, 'get_projects')
    def test_klocwork_query_ltoken(self, get_projects_mock, exists_mock):
        """ Check when there's not data available in the ltoken file matching the default server """
        exists_mock.return_value = True
        key_mock = mock.MagicMock(id='otp', name='otp')
        get_projects_mock.return_value = [key_mock]

        with self.assertRaises(TokenNotFoundError):
            with mock.patch("cmlib.kw.query.open", mock_open(read_data="")):
                KlocworkQuery('FOO')

    @mock.patch('os.path.exists')
    @mock.patch.object(KlocworkQuery, 'get_projects')
    def test_klocwork_query_ltoken_no_newline(self, get_projects_mock, exists_mock):
        """ Check when there's not data available in the ltoken file matching the default server """
        exists_mock.return_value = True
        get_projects_mock.return_value = [mock.MagicMock(id='otp', name='otp')]

        user = getpass.getuser()
        host, port = KLOCWORK_SERVER.split(':')
        read_data = """
            {host};{port};{user};0123456789abcdef
        """.format(host=host, port=port, user=user)

        with mock.patch("cmlib.kw.query.open", mock_open(read_data=read_data)):
            with mock.patch('cmlib.kw.util.run_thread') as run_thread_mock:
                run_thread_mock.return_value = [
                    '10.198.129.216  {fqdn} {host}'.format(fqdn=host, host=host)
                ]
                with KlocworkQuery('FOO', KLOCWORK_SERVER) as query:
                    ltoken = query.get_token()

        # Verify no new_line is present in the token
        self.assertNotIn('\n', ltoken)


if __name__ == '__main__':  # pragma: no cover
    unittest.main()
