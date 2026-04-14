#!/usr/bin/python
"""
# **************************************************************************************************
# *
# * (c) 2020 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     googletest/util_pytest.py
# *
# * Description:
# *     This library contains helper functions to parse and analyse Google Test results
# *
# **************************************************************************************************
"""
import unittest

from cmlib.googletest.util import read_percentage, get_google_test_pass_rates
from cmlib.googletest import GOOGLE_SUCCESS_RATE


class UtilTestCase(unittest.TestCase):
    """ Test the functions dedicated to read and parse GoogleTest summaries """

    # Tests for read_percentage
    def test_read_percentage(self):
        """ Happy path """
        line = "50%"
        self.assertEqual(read_percentage(line), 50)

    def test_read_percentage_as_str(self):
        """ Check that return value is an int """
        line = "50%"
        self.assertIsInstance(read_percentage(line), int)

    def test_read_percentage_as_int(self):
        """ Send an integer and expect for failures """
        line = 50
        self.assertRaises(TypeError, read_percentage, line)

    def test_read_percentage_as_none(self):
        """ Send None and expect for failure """
        line = None
        self.assertRaises(TypeError, read_percentage, line)

    # Tests for update_google_success_rate
    def test_update_google_success_rate(self):
        """ If nothing is provided return the default values """
        self.assertEqual(get_google_test_pass_rates(), GOOGLE_SUCCESS_RATE)
        self.assertDictEqual(get_google_test_pass_rates(), GOOGLE_SUCCESS_RATE)

    def test_update_google_success_rate_add_empty_results(self):
        """ If nothing is provided return the default values """
        new_success_rate = dict()
        self.assertEqual(get_google_test_pass_rates(new_success_rate), GOOGLE_SUCCESS_RATE)

    def test_update_google_success_rate_update_one_key(self):
        """ Update one key """
        new_success_rate = {'Success Rate': 100}
        self.assertNotEqual(get_google_test_pass_rates(new_success_rate), GOOGLE_SUCCESS_RATE)

    def test_update_google_success_rate_update_non_matching_key(self):
        """ Send a key that does not exist in the target dictionary """
        non_matching_key = {'I am not there': 0}
        self.assertEqual(get_google_test_pass_rates(non_matching_key), GOOGLE_SUCCESS_RATE)

    def test_update_google_success_rate_update_success_rate_plus_1(self):
        """ Update one key """
        success_rate_key = 'Success Rate'
        previous_success_rate = GOOGLE_SUCCESS_RATE.get(success_rate_key)
        new_success_rate = {success_rate_key: previous_success_rate + 1}

        # Calculate the the new array
        new_rates = get_google_test_pass_rates(new_success_rate)

        # Check that the dicts are not equal after the update
        self.assertNotEqual(new_rates, GOOGLE_SUCCESS_RATE)

        # Check that the new key is greater than the old value
        self.assertGreater(new_rates.get(success_rate_key), GOOGLE_SUCCESS_RATE[success_rate_key])


if __name__ == '__main__':  # pragma: no cover
    unittest.main()
