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
# * Filename:     warnings/parser_pytest.py
# *
# * Description:
# *
# *****************************************************************************
"""
import os
from unittest import TestCase, main, mock
from unittest.mock import mock_open

from cmlib.util.parser import attach_errors, search_files


class AttachErrorsTestCase(TestCase):
    """ Test Cases for attach_errors """

    def setUp(self) -> None:
        self.files_in_scope = ['dummy.log']

    def test_attach_errors(self):
        """ Check for default values empty """
        empty_collections = [[], set()]
        for empty in empty_collections:
            with self.subTest():
                warnings, errors = attach_errors(empty)

                # Check empty results are thrown
                self.assertListEqual([], warnings)

                # Check empty results are thrown
                self.assertListEqual([], errors)

    def test_attach_errors_file_not_exists(self):
        """ Check for default values empty """

        with mock.patch('cmlib.util.parser.os.path.exists', spec=os.path.exists) as exist_m:
            exist_m.return_value = False
            warnings, errors = attach_errors(self.files_in_scope)

        # Check empty results are thrown
        self.assertListEqual([], warnings)

        # Check empty results are thrown
        self.assertListEqual([], errors)

    def test_attach_errors_warnings_only_catch_none(self):
        """ Check when warnings_only is enabled errors should not be attached """
        data = 'Hello World'

        with mock.patch('cmlib.util.parser.codecs.open', mock_open(read_data=data)):
            with mock.patch('cmlib.util.parser.os.path.exists', spec=os.path.exists):
                _, errors = attach_errors(self.files_in_scope, warnings_only=True)

        # No errors should be returned
        self.assertEqual(0, len(errors))

    def test_attach_errors_warnings_only_catch_warning(self):
        """ Check when warnings_only is enabled errors should not be attached """
        data = 'warning:'
        with mock.patch('cmlib.util.parser.codecs.open', mock_open(read_data=data)):
            with mock.patch('cmlib.util.parser.os.path.exists', spec=os.path.exists):
                warnings, errors = attach_errors(self.files_in_scope, warnings_only=True)

        # Check one warning is returned
        self.assertEqual(1, len(warnings))

        # No errors should be returned
        self.assertEqual(0, len(errors))

    def test_attach_errors_single_error(self):
        """ Sends an error entry and check its caught """
        data = 'command not found'
        with mock.patch('cmlib.util.parser.codecs.open', mock_open(read_data=data)):
            with mock.patch('cmlib.util.parser.os.path.exists', spec=os.path.exists):
                _, errors = attach_errors(self.files_in_scope)

        # Check one warning is returned
        self.assertEqual(1, len(errors))

    def test_attach_errors_single_error_exception(self):
        """ Sends an error entry and check its caught and then removed by the second level """
        data = 'LOG_MSG_ERROR("Error: QCMAP not enabled.\n",0,0,0);'
        with mock.patch('cmlib.util.parser.codecs.open', mock_open(read_data=data)):
            with mock.patch('cmlib.util.parser.os.path.exists', spec=os.path.exists):
                _, errors = attach_errors(self.files_in_scope)

        # Check one warning is returned
        self.assertEqual(0, len(errors))

    def test_attach_errors_multiple_errors(self):
        """ Sends an error entry and check its caught """
        data = """command not found
            error: failed to write all data to echo: Broken pipe
            /usr/bin/install: cannot stat './readline.info': No such file or directory
            ** [install] Error 1
            line 220: CAS_CHIPSET_ALIAS: parameter null or not set
            cc1: fatal error: ./: No such file or directory
            make[4]: arm-linux-gnueabihf-gcc: Command not found
            /usr/bin/install: cannot change permissions of 'NEWS': No such file or directory
            /usr/bin/install: cannot create regular file 'NEWS': No such file or directory
            Can't open y.tab.[ch]: No such file or directory.
            /usr/bin/telsdk_console_app : telsdk_console_app artifact listed on .build/config/artifacts-denylist
            Try by adapting the project configuration
            kwcc: line 15: kwpython: Input/output error
            iw.o: error adding symbols: File in wrong format
            kwadmin: Connection to https://dpas007x.qh.us.conti.de:8092 refused.
            etree.so: undefined symbol: _Py_ZeroStruct"""

        with mock.patch('cmlib.util.parser.codecs.open', mock_open(read_data=data)):
            with mock.patch('cmlib.util.parser.os.path.exists', spec=os.path.exists):
                _, errors = attach_errors(self.files_in_scope)

        # Check that all errors are caught
        actual_errors = len(errors)
        expected_errors = len(data.splitlines())

        # Action!
        self.assertEqual(actual_errors, expected_errors)

    def test_attach_errors_multiple_errors_ignore(self):
        """ Error count to 0 """
        data = """ignored
            1/200 MemCheck #57: MockFlashScrubInternalTestBase.find_part_entry ....................................................***Exception: SegFault 6.99 sec
            2/3 MemCheck #2: tpPCL_persistence_client_library_test.tpPCLInit_getGroupId_ReturnWithoutError ......***Exception: SegFault 5.43 sec
            2/3 Test #2: tpPCL_persistence_client_library_test.tpPCLInit_getGroupId_ReturnWithoutError ......***Exception: SegFault 4.04 sec
            2/40 Test  #2: tpPCL_persistence_client_library_test.tpPCLInit_getGroupId_ReturnWithoutError ......***Exception: SegFault  0.46 sec
            printf("ERROR: %s:%d %s() " fmt, __FILE__, __LINE__, __FUNCTION__, ##__VA_ARGS__);
            snprintf(buffer_send,MAX_BUF_LEN,"ERROR: %s:%d %s() " fmt, __FILE__, __LINE__, __FUNCTION__, ##__VA_ARGS__);
            checking whether to disable 'command not found' messages... no
            Verbose errors: enabled (--disable-verbose)
            #define SCRUB_LOGE(fmt, ...) syslog(LOG_ERR, "%d:%d Error: %s:%u " fmt, getpid(), fs_gettid(), __func__, __LINE__, ## __VA_ARGS__)
            printf("mcm_ipc_srv_mgr_start: ERROR: 0x%x", err_code);
            fprintf(stderr, "setup_names: ERROR: foff=%lu, iterations=%lu, doff=%lu, ndirs=%lu, depth=%d\n", (unsigned long)foff, (unsigned long)iterations, (unsigned long)doff, (unsigned long)state->ndirs, depth);
            DEBUG:  TP-79520||Compilation stage broken on: otp-sa415m-3.y due to conti-wifi--wifimgr: ret_code=2||Defect
            tpLOG_debug: smd_modem_cas_irq_num G_error: Invalid pointer passed
        """

        with mock.patch('cmlib.util.parser.codecs.open', mock_open(read_data=data)):
            with mock.patch('cmlib.util.parser.os.path.exists', spec=os.path.exists):
                _, errors = attach_errors(self.files_in_scope)

        # Check that all errors are caught
        actual_errors = len(errors)
        expected_errors = 0

        # Action!
        self.assertEqual(actual_errors, expected_errors)


class SearchFilesTestCase(TestCase):
    """ Test Cases for search_files """

    def test_search_files(self):
        """ Check for empty results """
        empty_collections = [[], set(), [''], ['', '']]
        for empty in empty_collections:
            with self.subTest():
                self.assertListEqual([], search_files(empty))

    def test_search_files_local(self):
        """ Check for local files """
        with mock.patch('os.walk') as walk_mock:
            walk_mock.return_value = [
                ('/foo', ('bar',), ('baz',)),
                ('/foo/bar', (), ('spam', 'eggs')),
            ]

            # Action
            files = search_files('.')

        self.assertGreater(len(files), 0)


if __name__ == '__main__':  # pragma: no cover
    main()
