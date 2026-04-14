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
# * Filename:     django/query_pytest.py
# *
# * Description: Test cases for DjangoQuery
# *
# *****************************************************************************
"""
from http.client import HTTPResponse, NOT_FOUND, OK
from unittest import main, TestCase, mock
from urllib.error import HTTPError
from urllib.request import OpenerDirector

from cmlib.django.query import DjangoQuery
from cmlib.django.revisions import Project


class DjangoQueryTestCase(TestCase):
    """ Test for functions associated to JenkinsAPI """

    def setUp(self) -> None:
        """ Common settings """
        self.read_response = b'[{"id":1,"releases":["otp"],"project":"conti","revision":"master"}]'
        self.http_error_not_found = HTTPError('example.com', NOT_FOUND, 'Not Found', {}, None)

    def test_django_query(self):
        """ Check for instantiation """
        with DjangoQuery() as query:
            pass

        # There should be always an URL associated
        self.assertIsNotNone(query.url)

    @mock.patch.object(OpenerDirector, 'open')
    def test_django_query_send_get_json(self, opener_director_mock):
        """ Check for default call to send_get """
        http_response_mock = mock.create_autospec(HTTPResponse)
        http_response_mock.headers = {
            'Content-Type': 'application/json',
        }
        http_response_mock.read.return_value = self.read_response
        opener_director_mock.return_value = http_response_mock

        # Action
        with DjangoQuery() as query:
            revisions = query.send_get()

        # When a JSON entry is caught an instance of Project should be returned
        for revision in revisions:
            with self.subTest(revision):
                self.assertIsInstance(revision, Project)

    @mock.patch.object(OpenerDirector, 'open')
    def test_django_query_send_get_json_data(self, opener_director_mock):
        """ Check for default call to send_get with data on it """
        http_response_mock = mock.create_autospec(HTTPResponse)
        http_response_mock.headers = {
            'Content-Type': 'application/json',
        }
        http_response_mock.read.return_value = self.read_response
        opener_director_mock.return_value = http_response_mock

        # Action
        with DjangoQuery() as query:
            revisions = query.send_get(data={'project': 'conti'})

        # When a JSON entry is caught an instance of Project should be returned
        for revision in revisions:
            with self.subTest(revision):
                self.assertIsInstance(revision, Project)

    @mock.patch.object(OpenerDirector, 'open')
    def test_django_query_send_get_json_exception(self, opener_director_mock):
        """ Check for default call to send_get with an HTTP error """
        opener_director_mock.side_effect = self.http_error_not_found

        # Action
        with self.assertRaises(HTTPError):
            query = DjangoQuery()
            query.send_get(data={'project': 'conti'})

    def test_django_query_send_post(self):
        """ Check for default call to send_post with no payload """

        # Action
        with mock.patch('urllib.request.urlopen') as url_mock:
            url_mock.return_value = mock.MagicMock(code=OK)
            with DjangoQuery() as query:
                query.send_post()

        self.assertTrue(url_mock.called)

    def test_django_query_send_post_exception(self):
        """ Check for default call to send_post with no payload """

        # Action
        with mock.patch('urllib.request.urlopen') as url_mock:
            url_mock.side_effect = self.http_error_not_found
            with self.assertRaises(HTTPError):
                query = DjangoQuery()
                query.send_post()


if __name__ == '__main__':  # pragma: no cover
    main()
