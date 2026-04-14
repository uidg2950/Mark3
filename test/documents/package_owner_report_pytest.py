#!/usr/bin/python
"""
# *****************************************************************************
# *
# *  (c) 2020 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename:  documents/package_owner_report_pytest.py
# *
# *  Description:
# *
# ******************************************************************************
"""
import random
import unittest
from unittest import mock
from unittest.mock import mock_open

from cmlib.documents.package_owner_report import exclude_uuid, UUID_MAP, report_deviations, \
    PermissionsErrors
from cmlib.documents.package_owner_report import OwnerReportDocument
from cmlib.notification.notify import ReportNotification
from cmlib.repo.manifest import Manifest
from cmlib.repo.report import Report


class ReportDeviationsTestCase(unittest.TestCase):
    """ Test cases for report_deviations """

    def setUp(self) -> None:
        self.send_to = "Cosme.Fulanito"
        self.manifest_report_empty = Report(dict())

        manifest_mock = mock.create_autospec(Manifest, instance=True)
        manifest_mock.projects = {
            'p1/package/conti/conti-swl': mock.MagicMock()
        }
        manifest_dic = {
            'otp-imx8-3.y': manifest_mock
        }
        self.manifest_report = Report(manifest_dic)

        # Mock for Documents
        self.template = """\n<!-- CM_TITLE_INSERT_POINT -->\n<!-- CM_FOOTER_INSERT_POINT -->"""

    @mock.patch.object(ReportNotification, 'send')
    def test_report_deviations_empty(self, notification_mock):
        """ No notification should be sent on empty values """
        with mock.patch('cmlib.documents.document.codecs.open', mock_open(read_data=self.template)):
            report_document = OwnerReportDocument('dummy.txt', self.manifest_report_empty)
            report_deviations(report_document, self.send_to)

        self.assertFalse(notification_mock.called)

    @mock.patch('cmlib.documents.package_owner_report.ReportNotification.send')
    @mock.patch.object(OwnerReportDocument, 'calculate_owners_per_package')
    def test_report_deviations_unmatched_(self, calculate_mock, send_mock):
        """ Report should be notified it there's at least one deviation """
        package_owners = PermissionsErrors.FORBIDDEN
        group_members_str = PermissionsErrors.FORBIDDEN
        calculate_mock.return_value = (package_owners, group_members_str)

        with mock.patch('cmlib.documents.document.codecs.open', mock_open(read_data=self.template)):
            report_document = OwnerReportDocument('dummy.txt', self.manifest_report)

        with mock.patch('cmlib.documents.package_owner_report.open', mock_open()):
            with mock.patch('cmlib.documents.package_owner_report.ReportNotification.send_to'):
                report_deviations(report_document, self.send_to)

        self.assertTrue(send_mock.called)


class PackageOwnerReportUtilsTestCase(unittest.TestCase):
    """ Test the OwnerReportDocument class and its static functions """

    def test_exclude_uuid(self):
        """ Check that an explicit excluded value gets removed """
        uuid = random.choice(list(UUID_MAP.keys()))
        self.assertIsNone(exclude_uuid(uuid))

    def test_exclude_uuid_none(self):
        """ Check default behaviour """
        self.assertIsNone(exclude_uuid())

    def test_exclude_uuid_not_matching(self):
        """ Check that for non-matching patterns the result is not altered """
        uuid = 'jkwjnlnvzxnmsoiwpiursmxzmnsksirpow'
        self.assertEqual(exclude_uuid(uuid), uuid)

    def test_exclude_uuid_user(self):
        """ All individual users should be excluded """
        uuid = 'user/AIVC 07_IG_FA'
        self.assertIsNone(exclude_uuid(uuid))


class OwnerReportDocumentTestCase(unittest.TestCase):
    """ Test Cases for OwnerReportDocument """

    def test_owner_report_document_attribute_error(self):
        """ Test default constructor with emtpy values raises AttributeError """
        template = 'dummy.txt'
        manifest_report = dict()
        with self.assertRaises(AttributeError):
            OwnerReportDocument(template, manifest_report)


if __name__ == '__main__':  # pragma: no cover
    unittest.main()
