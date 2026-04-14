#!/usr/bin/python
"""
# ******************************************************************************
# *
# * (c) 2020 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename: confluence/query_pytest.py
# *
# * Description: Test functions related to communication with confluence
# *
# ******************************************************************************
"""
import unittest

from cmlib.confluence.query import forge_cql, EXACT, CONTAINS


class ForgeCQLTestCase(unittest.TestCase):
    """ Cases for forge_cql """

    def test_forge_cql_no_spaces(self):
        """ The CQL should not contain spaces but encoded values """
        cql = forge_cql("")
        self.assertEqual(cql.count(' '), 0)

        cql = forge_cql("", "")
        self.assertEqual(cql.count(' '), 0)

        cql = forge_cql("", "", "")
        self.assertEqual(cql.count(' '), 0)

        cql = forge_cql("TP")
        self.assertEqual(cql.count(' '), 0)

        cql = forge_cql("TP", "page")
        self.assertEqual(cql.count(' '), 0)

        cql = forge_cql("TP", "page", "foo")
        self.assertEqual(cql.count(' '), 0)

    def test_forge_cql_exact_search(self):
        """ Check that only exact matches are used """
        cql = forge_cql("TP", "page")
        self.assertTrue(EXACT in cql)

    def test_forge_cql_not_contains_search(self):
        """ Check that contains matches are used """
        cql = forge_cql("TP", "page", "title")
        self.assertFalse(CONTAINS in cql)


if __name__ == '__main__':  # pragma: no cover
    unittest.main()
