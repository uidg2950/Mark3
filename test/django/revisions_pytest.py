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
# * Filename:     django/revisions_pytest.py
# *
# * Description: Test cases for Project
# *
# *****************************************************************************
"""
from unittest import main, TestCase


from cmlib.django.revisions import Project


class ProjectTestCase(TestCase):
    """ Test for functions associated to Project """

    def setUp(self) -> None:
        self.release_single = ['otp-imx8-3.y']
        self.release_double = ['otp-sa415m-3.y', 'otp-sa515m-3.y']
        self.release_triple = ['otp-3.y', 'otp-sa415m-3.y', 'otp-sa515m-3.y']

        # Compare objects
        self.project_one = Project(dict(releases=self.release_single))
        self.project_two = Project(dict(releases=self.release_double))
        self.project_three = Project(dict(releases=self.release_triple))

    def test_project(self):
        """ Check for default instantiation """
        project = Project()
        project_str = project.__str__()

        # Check the object was instantiated
        self.assertIsNotNone(project)

        # Check that it can be printed
        self.assertIsInstance(project_str, str)

    def test_project_attr(self):
        """ Check for default instantiation with values """
        project = Project(dict(project="conti"))
        project_str = project.__str__()

        # Check the object was instantiated
        self.assertIsNotNone(project)

        # Check that it can be printed
        self.assertIsInstance(project_str, str)

    def test_project_sorted(self):
        """ Check that Project can be sorted based on releases """

        # Generate two objects anc check that the order gets reversed

        projects = [self.project_one, self.project_two, self.project_three]
        projects_sorted = sorted(projects, reverse=True)
        projects_manually_sorted = [self.project_three, self.project_two, self.project_one]

        self.assertSequenceEqual(projects_sorted, projects_manually_sorted)

    def test_project_le(self):
        """ Check that Project can be compared """
        self.assertLessEqual(self.project_one, self.project_two)

    def test_project_eq(self):
        """ Check that Project can be compared """
        self.assertEqual(self.project_one, self.project_one)

    def test_project_neq(self):
        """ Check that Project can be compared """
        self.assertNotEqual(self.project_one, self.project_two)

    def test_project_gt(self):
        """ Check that Project can be compared """
        self.assertGreater(self.project_two, self.project_one)

    def test_project_ge(self):
        """ Check that Project can be compared """
        self.assertGreaterEqual(self.project_one, self.project_one)


if __name__ == '__main__':  # pragma: no cover
    main()
