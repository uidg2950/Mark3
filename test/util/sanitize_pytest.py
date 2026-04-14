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
# * Filename:     util/sanitize_pytest.py
# *
# * Description:  Test Cases for Sanitize utilies
# *
# *****************************************************************************
"""
import unittest

from cmlib.util.sanitize import sanitize_dependency


class SanitizeDependencyTestCase(unittest.TestCase):
    """ Test Cases for sanitize_dependency """

    def test_sanitize_dependency(self):
        """ Check for an empty dependency """
        sanitized = sanitize_dependency("")

        # Check a empty list is returned
        self.assertIsInstance(sanitized, list)
        self.assertCountEqual(sanitized, [])

    def test_sanitize_dependency_dot(self):
        """ Check that strange characters are skipped """
        dependency = ' 2067241- 2067252, 2067263. 2067274'
        expected = ['2067241', '2067252', '2067263', '2067274']
        sanitized = sanitize_dependency(dependency)

        # Check tha the strange characters are not counted
        self.assertEqual(expected, sanitized)


if __name__ == '__main__':  # pragma: no cover
    unittest.main()
