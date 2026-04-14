#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2020 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     notify_pytest.py
# *
# * Description:    Add tests for notifications
# *
# *****************************************************************************
"""
from unittest import main, TestCase, mock
from unittest.mock import mock_open
from email.mime.multipart import MIMEMultipart

from cmlib.notification.notify import Notification, ReportNotification
from cmlib.util.util import email_defaults


class NotificationTestCase(TestCase):
    """ Tests for Notification """

    def setUp(self) -> None:
        """ Default values for email """
        self.from_name = email_defaults['build_user']
        self.from_email = email_defaults['build_user_email']
        self.send_to = 'cosme.fulanito@continental.com'
        self.filename = 'dummy.txt'

    def test_constructor_default(self):
        """ Check for default behaviour """
        notification = Notification(self.from_name, self.from_email, self.send_to, self.filename)

        # Test filename property
        self.assertEqual(self.filename, notification.filename)

        # Test subject is equal to filename
        self.assertEqual(self.filename, notification.subject)

        # Test sent_to should always return a str
        self.assertEqual(self.send_to, notification.send_to)
        self.assertIsInstance(notification.send_to, str)

        # Check that MIMEMultipart is generated
        self.assertIsInstance(notification.msg, MIMEMultipart)

        # Check that the file gets categorized as txt
        self.assertEqual(notification.content_type, 'text/plain')

    def test_send(self):
        """ Check send calls """
        notification = Notification(self.from_name, self.from_email, self.send_to, self.filename)

        # test the HTTP request when the response is successful 200
        with mock.patch('cmlib.notification.notify.http_request') as response_mock:
            with mock.patch('cmlib.notification.notify.codecs.open', mock_open(read_data="1)")):
                response_mock.return_value = mock.MagicMock(status_code=200)
                notification.send()

        self.assertTrue(response_mock.called)

    def test_constructor_send_to_str(self):
        """ Send a str as 'Send-To' address """
        notification = Notification(self.from_name, self.from_email, self.send_to, self.filename)

        # Test sent_to should always return a str
        self.assertEqual(self.send_to, notification.send_to)
        self.assertIsInstance(notification.send_to, str)

    def test_constructor_send_to_list(self):
        """ Send a list as 'Send-To' address """
        sent_to = [self.send_to]
        notification = Notification(self.from_name, self.from_email, sent_to, self.filename)

        # Test sent_to should always return a str
        self.assertNotEqual(sent_to, notification.send_to)
        self.assertIsInstance(notification.send_to, str)


class ReportNotificationTestCase(TestCase):
    """ Test for ReportNotification """

    def setUp(self) -> None:
        """ Default values for email """
        self.from_name = email_defaults['build_user']
        self.from_email = email_defaults['build_user_email']
        self.send_to = 'cosme.fulanito@continental.com'
        self.subject = 'Test'
        self.filename = 'dummy.txt'

    def test_constructor_default(self):
        """ Check for default behaviour """
        notification = ReportNotification(self.from_name, self.from_email, self.send_to,
                                          self.filename, self.subject)

        # Check that the subject can be inquired
        self.assertEqual(notification.subject, self.subject)


if __name__ == '__main__':  # pragma: no cover
    main()
