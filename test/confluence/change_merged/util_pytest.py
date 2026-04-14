#!/usr/bin/python
"""
# **************************************************************************************************
# *
# * (c) 2020-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     confluence/change_merged/util_pytest.py
# *
# * Description:
# *     Contains helper functions to parse and analyse the Confluence for Merged Changes
# *
# **************************************************************************************************
"""
import unittest
from datetime import datetime
from unittest import mock

from cmlib.confluence.change_merged.change_merged import ChangeMerged
from cmlib.confluence.change_merged.util import get_page_name, get_weeks_in_year, upload_attachment, \
    add_change_to_list
from cmlib.confluence.change_merged.util import count_weeks_in_year
from cmlib.confluence.query import Query


class CountWeeksInYearTestCase(unittest.TestCase):
    """ Test the functions dedicated to submit 'Change Merged' summaries """

    def test_count_weeks_in_year_2020(self):
        """ Test year 2020 which we already know contains 52 weeks """
        year = 2020
        *_, weeks = count_weeks_in_year(year)
        self.assertEqual(weeks, 52)

    def test_count_weeks_in_year_0(self):
        """ Test for year 0 which is not  in range """
        with self.assertRaises(ValueError):
            count_weeks_in_year(0)

    def test_count_weeks_in_year_none(self):
        """ Sending a None value returns an exception """
        with self.assertRaises(TypeError):
            count_weeks_in_year(None)

    def test_count_weeks_in_year_2000_to_2004(self):
        """ Test in a range of 4 years """
        for year in range(2000, 2004):
            with self.subTest(i=year):
                *_, weeks = count_weeks_in_year(year)
                self.assertEqual(weeks, 51)


class GetWeeksInYear(unittest.TestCase):
    """ Test the functions dedicated to submit 'Change Merged' summaries """

    def test_get_weeks_in_year_2020(self):
        """ Check that the year 2020 computes a list of len 53 """
        year = 2020
        weeks_in_year = get_weeks_in_year(year)

        # A list is returned
        self.assertIsInstance(weeks_in_year, list)
        # Check for 53 weeks in 2020
        self.assertEqual(53, len(weeks_in_year))
        # The first element of the first tuple corresponds to the same year
        self.assertEqual(year, weeks_in_year[-1][0])

    def test_get_weeks_in_year_0(self):
        """ Test for year 0 which is not in range """
        with self.assertRaises(ValueError):
            get_weeks_in_year(0)

    def test_get_weeks_in_year_none(self):
        """ Sending a None value returns an exception """
        with self.assertRaises(TypeError):
            get_weeks_in_year(None)


class GetPageNameTestCase(unittest.TestCase):
    """ Test Cases for get_page_name """

    def test_get_page_name(self):
        """ Verify a standard calendar week """
        event_type = 'merged'
        iso_day = (2021, 10, 2)
        expected_result = 'Merged Changes 2021CW10 (08 Mar - 14 Mar)'
        page_name = get_page_name(event_type, iso_day)

        self.assertEqual(page_name, expected_result)


class UploadAttachmentTestCase(unittest.TestCase):
    """ Test cases for upload_attachment """

    def setUp(self) -> None:
        self.handler = mock.create_autospec(Query)
        self.page_id = '274825387'
        self.attachment_id = '274825390'
        self.changes_list = [
            {
                'server_id': '6f6045d6-ac75-396c-9b0d-e3c82f291d58',
                'change_number': '2032976',
                'date': datetime(2021, 3, 15, 23, 44, 35),
                'subject': 'CPL-24722: Added mk file to install SFE on Conmod',
                'uploader': 'raj.pandey-ext',
                'ticket_id': 'CPL-24722',
                'change_url': 'https://buic-scm-zu.automotive-wan.com:8443/2032976',
                'branch': 'otp-sa515m-3.y',
                'base': 'TBD',
                'project': 'p1/project/vivace/specs',
                'committer': 'raj.pandey-ext'
            }
        ]

    def test_upload_attachment(self):
        """ Verify that the contents for a change list can but dumped in JSON """
        upload_attachment(self.handler, self.page_id, self.attachment_id, self.changes_list)

        # Only check that the handler calls for upload
        self.assertTrue(self.handler.update_attachment.called)


class AddChangeToListTestCase(unittest.TestCase):
    """ Test cases for add_change_to_list """

    def test_add_change_to_list(self):
        """ Check that a empty list gets a change added """
        change = ChangeMerged({'patchset_revision': '3681e33ca93aef71f22fc3fcb4f070ac9d78ee83'})
        attachment_list = add_change_to_list([], change)
        self.assertListEqual(attachment_list, [change.__dict__])


if __name__ == '__main__':  # pragma: no cover
    unittest.main()
