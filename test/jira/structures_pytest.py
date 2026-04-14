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
# * Filename:     jira/structures_pytest.py
# *
# * Description:  Test for Jira Structures
# *
# *****************************************************************************
"""
from unittest import mock, TestCase, main

from jira.resources import IssueLink, Issue

from cmlib.jira.structures import jira_ticket


class JiraTicketTestCase(TestCase):
    """  Test Cases for structures """

    def setUp(self) -> None:
        self.ticket = jira_ticket()

    def test_add_issuelinks_none(self):
        """ Test for empty values in iIssuelinks """
        self.ticket.add_issuelinks(None)

        self.assertSetEqual(self.ticket.iIssuelinks, set())

    def test_add_issuelinks_single(self):
        """ Test for single values in iIssuelinks """
        mock_issue_link_list = [mock.create_autospec(IssueLink)]
        self.ticket.add_issuelinks(mock_issue_link_list)

        # Check the Link was introduced
        self.assertCountEqual(self.ticket.iIssuelinks, mock_issue_link_list)

    def test_add_issuelinks_single_outwardissue(self):
        """ Test for single values in iIssuelinks with outwardIssue """
        mock_outward_issue = mock.create_autospec(Issue)
        mock_outward_issue.fields = mock.MagicMock()
        mock_outward_issue.fields.summary = ''

        mock_issue_link = mock.create_autospec(IssueLink)
        mock_issue_link.outwardIssue = mock_outward_issue

        mock_issue_link_list = [mock_issue_link]

        self.ticket.add_issuelinks(mock_issue_link_list)

        # Check the Link was introduced
        self.assertCountEqual(self.ticket.iIssuelinks, mock_issue_link_list)

    def test_add_issuelinks_single_inwardissue(self):
        """ Test for single values in iIssuelinks with inwardIssue """
        mock_inward_issue = mock.create_autospec(Issue)
        mock_inward_issue.fields = mock.MagicMock()
        mock_inward_issue.fields.summary = ''

        mock_issue_link = mock.create_autospec(IssueLink)
        mock_issue_link.inwardIssue = mock_inward_issue

        mock_issue_link_list = [mock_issue_link]

        self.ticket.add_issuelinks(mock_issue_link_list)

        # Check the Link was introduced
        self.assertCountEqual(self.ticket.iIssuelinks, mock_issue_link_list)

    def test_add_issuelinks_duplicated(self):
        """ Test for duplicated values in iIssuelinks """
        mock_issue_link = mock.create_autospec(IssueLink)
        mock_issue_link_list = [mock_issue_link, mock_issue_link]
        self.ticket.add_issuelinks(mock_issue_link_list)

        # Check the Link was introduced
        self.assertEqual(len(self.ticket.iIssuelinks), 1)


if __name__ == '__main__':  # pragma: no cover
    main()
