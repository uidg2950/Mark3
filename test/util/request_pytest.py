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
# * Filename:     request_pytest.py
# *
# * Description: Add tests for request utility
# *
# *****************************************************************************
"""
from unittest import TestCase, mock
import requests
from cmlib.util.request import http_request


class HttpRequestTestCase(TestCase):
    """ Test Cases for http_request """
    def setUp(self) -> None:
        """ Default values for request """
        self.url = "http://dummy:3000"
        self.method = "POST"
        self.params = {}
        self.json = {}

        self.request_mock = mock.patch('cmlib.util.request.requests.request')

    def test_http_request(self):
        """ Check request for method POST """
        with self.request_mock as request_mock:
            request_mock.return_value = mock.MagicMock(status_code=201)
            response = http_request(self.url, self.method, json=self.json)

        self.assertTrue(request_mock.called)
        self.assertIsNotNone(response)

    def test_http_request_none(self):
        """ Check request for method POST """
        with self.request_mock as request_mock:
            request_mock.return_value = None
            response = http_request(self.url, self.method, json=self.json)

        self.assertIsNone(response)

    def test_http_request_exception(self):
        """ test that exception is raised for HTTP request error """
        with self.request_mock as request_mock:
            request_mock.side_effect = requests.exceptions.RequestException()
            response = http_request(self.url, self.method, json=self.json)

        self.assertIsNone(response)
