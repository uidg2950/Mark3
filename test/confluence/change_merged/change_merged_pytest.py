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
# * Filename:     confluence/change_merged/change_merged_pytest.py
# *
# * Description:
# *     Contains helper functions to parse and analyse the Confluence for Merged Changes
# *
# **************************************************************************************************
"""
import copy
import unittest
from datetime import datetime

from cmlib.confluence.change_merged.change_merged import ChangeMerged

ATTRS = {
    'base': None,
    'branch': 'master',
    'change_url': 'https://buic-scm-fr.automotive-wan.com:8443/1662948',
    'committer': 'Cosme.Fulanito',
    'date': '07/22/20 00:26:21',
    'project': 'p1/package/conti/conti-nadif-hal',
    'subject': 'TP-64034: [NADIF-HAL master] Removing Change id 1210144',
    'uploader': 'Pablo.Problemas',
    'change_number': '1662948',
    'patchset_revision': '3681e33ca93aef71f22fc3fcb4f070ac9d78ee83',
}

ATTRS_DATETIME = copy.deepcopy(ATTRS)
ATTRS_DATETIME['date'] = datetime.now()


class ChangeMergedTestCase(unittest.TestCase):
    """ Test for ChangeMerged """

    def test_change_merged(self):
        """ Check default constructor """
        with self.assertRaises(AttributeError):
            ChangeMerged(None)

    def test_change_merged_empty_attrs(self):
        """ Check constructor with empty attrs"""
        attrs = dict()
        change_merged = ChangeMerged(attrs)

        # All attributes must be empty
        self.assertFalse(any(getattr(change_merged, var) for var in vars(change_merged)))

    def test_change_merged_full_constructor(self):
        """ Check constructor with all values """
        attrs = ATTRS.copy()
        change_merged = ChangeMerged(attrs)

        # All attributes must be empty
        self.assertTrue(any([getattr(change_merged, var) for var in vars(change_merged)]))

    def test_change_merged_full_constructor_datetime(self):
        """ Check constructor with all values and a datetime included """
        attrs = ATTRS_DATETIME.copy()
        change_merged = ChangeMerged(attrs)

        # All attributes must be empty
        self.assertTrue(any([getattr(change_merged, var) for var in vars(change_merged)]))

    def test_change_merged_email(self):
        """ Check that no full emails are allowed """
        attrs = ATTRS.copy()
        attrs['committer'] = attrs['committer'] + '@domain.com'
        change_merged = ChangeMerged(attrs)

        # @ and domain must be filtered out
        self.assertNotIn('@', change_merged.committer)

    def test_change_merged_str(self):
        """ Check that the tostring representation is a str """
        attrs = ATTRS.copy()
        change_merged = ChangeMerged(attrs)

        self.assertIsInstance(str(change_merged), str)

    def test_change_merged_not_equal(self):
        """ Check that based on the change_number the objects are not equal """
        attrs = ATTRS.copy()
        patchset_revision = attrs['patchset_revision']

        change_merged = ChangeMerged(attrs)

        # Generate another object with change_number + 1
        attrs1 = ATTRS.copy()
        attrs1['patchset_revision'] = patchset_revision[::-1]
        change_merged_plus_one = ChangeMerged(attrs1)

        # @ and domain must be filtered out
        self.assertNotEqual(change_merged, change_merged_plus_one)


if __name__ == '__main__':  # pragma: no cover
    unittest.main()
