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
# * Filename: util_pytest.py
# *
# *
# * Description: Representation of the Jenkins Triggers for CRON
# *
# *****************************************************************************
"""
import unittest

from cmlib.confluence.weekly_triggers.util import get_url_basename, parse_day_of_week
from cmlib.util.util import jenkins_host


class GetBasenameTestCase(unittest.TestCase):
    """ Test cases for get_url_basename """
    def test_get_url_basename(self):
        """ Test a regular jenkins url """
        url = 'https://{}/job/HTP-APP-SA515M-THICK-3Y-WEEKLY/'.format(jenkins_host)
        self.assertEqual('HTP-APP-SA515M-THICK-3Y-WEEKLY', get_url_basename(url))


class ParseDayOfWeekTestCase(unittest.TestCase):
    """ Test cases for parse_day_of_week """

    def test_parse_day_of_week_single_numeric_day(self):
        """ Test for a single numeric day, both str and int """

        for dow in [6, '6']:
            with self.subTest(i=dow):
                verbose = parse_day_of_week(dow)

                # Check that 6 is a Saturday
                self.assertIn('Saturday', verbose)

                # Check for format
                self.assertRegex(verbose, r'.*, around')

    def test_parse_day_of_week_even_days(self):
        """ Test for ranges of even days """
        dow = ','.join(str(i) for i in range(1, 8, 2))
        with self.subTest(i=dow):
            verbose = parse_day_of_week(dow)

            # Check that 6 is a Saturday
            self.assertIn('Monday,Wednesday,Friday,Sunday', verbose)

            # Check for format
            self.assertRegex(verbose, r'.*, around')


if __name__ == '__main__':  # pragma: no cover
    unittest.main()
