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
# * Filename:     jenkins/parsers_pytest.py
# *
# * Description: Test cases for Jenkins Parsers Utilities
# *
# *****************************************************************************
"""
import unittest
import xml.etree.ElementTree as ET

from cmlib.jenkins.parsers import get_gerrit_project_branches

SINGLE_BRANCH = '''<com.sonyericsson.hudson.plugins.gerrit.trigger.hudsontrigger.data.GerritProject>
  <compareType>PLAIN</compareType>
  <pattern>p1/project/otp-hal/manifest</pattern>
  <branches>
    <com.sonyericsson.hudson.plugins.gerrit.trigger.hudsontrigger.data.Branch>
      <compareType>PLAIN</compareType>
      <pattern>{pattern}</pattern>
    </com.sonyericsson.hudson.plugins.gerrit.trigger.hudsontrigger.data.Branch>
  </branches>
  <disableStrictForbiddenFileVerification>false</disableStrictForbiddenFileVerification>
</com.sonyericsson.hudson.plugins.gerrit.trigger.hudsontrigger.data.GerritProject>'''

EMPTY_BRANCH = '''<com.sonyericsson.hudson.plugins.gerrit.trigger.hudsontrigger.data.GerritProject>
  <compareType>PLAIN</compareType>
  <pattern>p1/project/otp-hal/manifest</pattern>
  <branches>
    <com.sonyericsson.hudson.plugins.gerrit.trigger.hudsontrigger.data.Branch>
      <compareType>PLAIN</compareType>
      <pattern />
    </com.sonyericsson.hudson.plugins.gerrit.trigger.hudsontrigger.data.Branch>
  </branches>
  <disableStrictForbiddenFileVerification>false</disableStrictForbiddenFileVerification>
</com.sonyericsson.hudson.plugins.gerrit.trigger.hudsontrigger.data.GerritProject>'''


class GetGerritProjectBranchesTestCase(unittest.TestCase):
    """ Test for functions associated to copyright_file_filter"""

    def test_get_gerrit_project_branches(self):
        """ Check default behaviour of the function by testing a single entry that needs to be
        returned in a list """

        pattern = 'otp-hal-mdm9x28-r00005.1-2.50.2-1.y'
        project = ET.fromstring(SINGLE_BRANCH.format(pattern=pattern))
        self.assertListEqual([pattern], get_gerrit_project_branches(project))

    def test_get_gerrit_project_branches_empty_entry(self):
        """ Test for an empty patter being filtered from the result """
        project = ET.fromstring(EMPTY_BRANCH)

        # No elements present in the result
        self.assertEqual(len(get_gerrit_project_branches(project)), 0)


if __name__ == '__main__':  # pragma: no cover
    unittest.main()
