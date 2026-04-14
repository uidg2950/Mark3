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
# * Filename:     gerrit/access_pytest.py
# *
# * Description:
# *
# *****************************************************************************
"""
import unittest

from cmlib.gerrit.access import ProjectAccessInfo, PermissionRuleInfo


class PermissionRuleInfoTestCase(unittest.TestCase):
    """ Test cases for PermissionRuleInfo """

    def test_permission_rule_info_empty(self):
        """ Check for empty instantiation """
        permission_rule_info = PermissionRuleInfo()
        for attribute, value in vars(permission_rule_info).items():
            # Check that all attributes are None
            with self.subTest(attribute):
                self.assertIsNone(value)

    def test_permission_rule_info_default(self):
        """ Check for default instantiation """
        data = dict()
        permission_rule_info = PermissionRuleInfo(data)
        for attribute, value in vars(permission_rule_info).items():
            # Check that all attributes are None
            with self.subTest(attribute):
                self.assertIsNone(value)

    def test_permission_rule_full(self):
        """ Check for instantiation where all attributes are set """
        data = dict(action="ALLOW", min=-2, max=2, force=True)
        permission_rule_info = PermissionRuleInfo(data)
        for attribute, value in vars(permission_rule_info).items():
            # Check that all attributes are None
            with self.subTest(attribute):
                self.assertIsNotNone(value)


class ProjectAccessInfoTestCase(unittest.TestCase):
    """ Test for functions associated to ProjectAccessInfo """

    def test_project_access_info_empty(self):
        """ Check for empty instantiation """
        project_access_info = ProjectAccessInfo()
        for attribute, value in vars(project_access_info).items():
            # Check that all attributes are None
            with self.subTest(attribute):
                self.assertIsNone(value)

    def test_project_access_info(self):
        """ Check for default instantiation """
        data = dict()
        project_access_info = ProjectAccessInfo(data)
        for attribute, value in vars(project_access_info).items():
            # Check that all attributes are None
            with self.subTest(attribute):
                self.assertIsNone(value)


if __name__ == '__main__':  # pragma: no cover
    unittest.main()
