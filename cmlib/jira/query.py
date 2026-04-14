#!/usr/bin/python
"""
# ******************************************************************************
# *
# *   (c) 2017-2026 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:    query.py
# *
# *   Description: This file contains the class for accessing Jira issues
# *
# *                This script requires JIRA python module.
# *
# ****************************************************************************
"""
from jira import JIRA, JIRAError
from cmlib.jira.util import jira_server, jira_server_id, customer_projects
from cmlib.jira.util import invalid_types, readTicket, readLink
from cmlib.jira.util import get_platform_from_release, get_excluded_components
from cmlib.jira.util import get_responsible_organizations, get_requesting_project
from cmlib.jira.structures import jira_ticket


class Query:
    """ class for accessing Jira issues """

    def __init__(self):
        self._token = jira_server_id
        auth_header = "Bearer {}".format(self._token)

        try:
            self.client = JIRA(server=jira_server,
                               options={'headers': {'Authorization': auth_header}})
            self.field_map = {field['name']: field['id'] for field in self.client.fields()}
        except JIRAError as jira_error:
            print("ERROR {}: {}".format(jira_error.status_code, jira_error.url))
            self.client = None

    def get_ticket_info(self, ticket_id):
        """
        Retrieves information about a Jira ticket by its ID.

        Args:
            ticket_id: The ID of the Jira ticket to retrieve.

        Returns:
            A dictionary containing the ticket's field data if successful,
            or None if an error occurs during the request.
        """
        try:
            ticket = self.client.issue(ticket_id)
            result = ticket.fields
        except JIRAError as e:
            print("ERROR: {}:{}".format(e.status_code, e.text))
            result = None

        return result

    def get_ticket_raw(self, ticket_id):
        """
        Retrieves the raw Jira ticket object by its ID.

        Args:
            ticket_id: The ID of the Jira ticket to retrieve.

        Returns:
            The raw Jira ticket object if successful, or None if an error occurs.
        """
        try:
            ticket = self.client.issue(ticket_id)
            result = ticket
        except JIRAError as e:
            print("ERROR: {}:{}".format(e.status_code, e.text))
            result = None

        return result

    def search_tickets(self, search=None):
        """
        Searches for Jira tickets based on a query.

        Args:
            search: Query string. If None, no search is performed.

        Returns:
            List of processed Jira tickets or an empty list if no tickets are found.
        """
        ticket_list = []
        if search:
            print("Search: {}".format(search))
            tickets = []
            try:
                total = 0
                obtained = 500

                while obtained == 500:
                    print("Obtaining tickets starting at {}".format(total))
                    issues = self.client.search_issues(jql_str=search, startAt=total,
                                                       maxResults=obtained)
                    tickets += issues
                    obtained = len(issues)
                    total += obtained

                print("Found {} tickets".format(obtained))

            except JIRAError as e:
                print("ERROR: {}:{}".format(e.status_code, e.text))
            except ValueError as err:
                print("ERROR: {}".format(str(err)))


            for aTicket in tickets:
                temp_ticket = jira_ticket()
                ticket_project, ticket_number = str(aTicket).split('-')
                temp_ticket.set_project(ticket_project)
                temp_ticket.set_number(ticket_number)
                temp_ticket = readTicket(temp_ticket, aTicket.fields, self)
                ticket_list.append(temp_ticket)
        else:
            print("No search received!")

        return ticket_list

    def get_tickets_by_integrated_into(self, integrated_into, project='TP'):
        responsible_organizations = get_responsible_organizations(project)
        search_template = r'''project = "{project}" AND "Integrated into" = "{integrated}" AND
        ( type in ("Problem Report (PR)", "Story", "Sub-task") OR (type = "Epic" AND
        Epic-Type != "Feature" AND (component is EMPTY OR component not in ("TP_NonFeature")) ))
        AND "Responsible Organization" in ({res_org}) AND (Resolution is EMPTY OR Resolution
        not in (Duplicate, Rejected, Obsolete))'''
        search = search_template.format(integrated=integrated_into, project=project,
                                        res_org=responsible_organizations)

        return self.search_tickets(search)

    def get_rrr_blockers(self, jira_variant_tag):
        search_template = r'''type = "Problem Report (PR)"
        AND resolution = unresolved AND labels in ("RRR_Blocker")
        AND project = "TP" AND variants in ({variant})'''
        search = search_template.format(variant=jira_variant_tag)

        return self.search_tickets(search)

    def exclude_components(self, excluded_components=[]):
        """
        Generates a JQL condition to exclude specific components.

        Args:
            excluded_components: List of components/labels to exclude.

        Returns:
            Exclusion string.
        """
        mysearch = ""
        for excluded in excluded_components:
            if excluded == 'TVIP':
                mysearch += ' AND "Domain/SubDomain" not in (TVIP)'
            if excluded == 'HAL':
                mysearch += ' AND labels not in (HAL)'
        return mysearch

    def get_remaining_tickets(self, aVariant, aProject='TP', aOtpRelease=None):
        search = r'project = "{}" AND type = "Problem Report (PR)" AND status not in (Done,' \
                 r' Delivered,Approved,Closed) AND Variants in ({}) '\
                 r' AND "Responsible Organization"' \
                 r' in ({}) AND (Resolution is EMPTY OR Resolution not in (Duplicate, Rejected, ' \
                 r'Obsolete))'
        responsible_organizations = get_responsible_organizations(aProject)
        search = search.format(aProject, aVariant, responsible_organizations)
        if aOtpRelease:
            excluded_components = get_excluded_components(aOtpRelease)
            if excluded_components:
                search += self.exclude_components(excluded_components)
        return self.search_tickets(search)

    def get_pd_tickets(self, aOtpRelease, aVariant=None, aProject='TP'):
        ticket_list = []
        responsible_organizations = get_responsible_organizations(aProject)
        for cp in customer_projects[aOtpRelease]:
            #Requesting Project
            search = r'project = "{project}" AND status not in (Closed,Releasing) AND ' \
                '"Requesting Projects" = "{cp}" AND type in ("Problem Report (PR)", "Epic") AND ( Resolution ' \
                'is EMPTY OR Resolution not in (Duplicate, Rejected, Obsolete, "Won\'t Solve")) ' \
                'AND "Responsible Organization" ' \
                'in ({res_org})'.format(project=aProject, cp=cp, res_org=responsible_organizations)
            if aVariant:
                search += ' AND Variants in ({})'.format(aVariant)

            excluded_components = get_excluded_components(aOtpRelease)
            if excluded_components:
                excluded_search = self.exclude_components(excluded_components)
                search += excluded_search
            else:
                excluded_search = ""

            ticket_list.extend(self.search_tickets(search))

        return ticket_list

    def get_customer_tickets(self, aOtpRelease, aVariant=None, aProject='TP'):
        responsible_organizations = get_responsible_organizations(aProject)
        requesting_project = get_requesting_project(aProject)
        search = r'project = "{project}" AND status not in (Closed,Releasing) ' \
            'AND type in ("Problem Report (PR)", "Epic") ' \
            'AND ( Resolution is EMPTY OR Resolution not in (Duplicate, Rejected)) '\
            'AND ("Requesting Projects" not in ({req_proj})) '\
            'AND "Responsible Organization" in ({res_org})'.format(project=aProject,
                                                                   req_proj=requesting_project,
                                                                   res_org=responsible_organizations)
        if aVariant:
            search += ' AND Variants in ({})'.format(aVariant)

        excluded_components = get_excluded_components(aOtpRelease)
        if excluded_components:
            excluded_search = self.exclude_components(excluded_components)
            search += excluded_search

        return self.search_tickets(search)

    def get_programEpic_tickets(self, aRelease, aProject='TP'):
        aRelease = aRelease.replace(".", "\\\\.")
        responsible_organizations = get_responsible_organizations
        search = r'project = "{project}" AND type in ("Epic") AND Epic-Type = "Feature" AND ' \
            'fixVersion in versionMatch("^{release}.*") AND (resolution not in ("Rejected", ' \
            '"Duplicate", "Obsolete", "Won\'t Solve") OR resolution ' \
            'is EMPTY) AND "Responsible Organization" in ({res_org})'.format(project=aProject,
                                                                             release=aRelease,
                                                                             res_org=responsible_organizations)

        return self.search_tickets(search)

    def get_epic_link(self, ticket_id, project='TP'):
        """
        Searches for tickets linked to an Epic.

        Args:
            ticket_id: The Epic ticket ID.
            project: The Jira project to search in (default 'Telematics Platform').

        Returns:
            List of tickets linked to the specified Epic.
        """
        search = r'project = "{}" AND "Epic Link" = {ticket}'.format(project, ticket=ticket_id)

        return self.search_tickets(search)

    def get_programEpics_major(self, aRelease, aProject='TP'):
        responsible_organizations = get_responsible_organizations(aProject)
        if aRelease != "":
            # Calculate major release
            major = (aRelease.split("."))[0]
            major = major.replace(".", "\\\\.")
            search = r'project = "{project}" AND type in ("Epic") AND Epic-Type = "Feature" AND ' \
                'fixVersion in versionMatch("{major}.*") AND status not in (Releasing,Closed) ' \
                'AND(resolution not in (Rejected, Obsolete, Duplicate, "Won\'t Solve") ' \
                'OR resolution is EMPTY) AND "Responsible Organization" in ' \
                '({res_org})'.format(project=aProject, major=major, res_org=responsible_organizations)
        else:
            search = r'project = "{project}" AND type in ("Epic") AND Epic-Type = "Feature" AND ' \
                'fixVersion is not EMPTY AND status not in (Releasing,Closed) AND ' \
                '(resolution not in (Rejected, Obsolete, Duplicate, "Won\'t Solve") OR ' \
                'resolution is EMPTY) AND "Responsible ' \
                'Organization" in ({res_org})'.format(project=aProject,
                                                      res_org=responsible_organizations)

        return self.search_tickets(search)

    def get_pr_by_affected_testcase(self, aTestcase_id, aSW_variant, aProject='TP'):
        # Query for TVIP requires Domain/SubDomain = TVIP and exclude de variant field
        if aSW_variant.__contains__('TVIP'):
            variant_statement = ' AND "Domain/SubDomain" = TVIP'
        else:
            variant_statement = ' AND (Variants is EMPTY OR Variants in ({sw_variant}))'
            variant_statement = variant_statement.format(sw_variant=aSW_variant)

        search = r'project = "{project}" AND type in ("Problem Report (PR)","Epic", Story) AND ' \
                 r'"Affected Testcase ID" ~ {testcase_id} AND status not in (Delivered, Closed, ' \
                 r'Done, Releasing){variant_statement}'
        search = search.format(project=aProject, testcase_id=aTestcase_id,
                               variant_statement=variant_statement)

        return self.search_tickets(search)

    def get_showstoppers_since(self, baseline_date, release="otp-1.y", aProject='TP'):
        '''
        '''
        platform = get_platform_from_release(release)
        responsible_organizations = get_responsible_organizations(aProject)
        search = r'project = "{project}" AND type in ("Problem Report (PR)") and Severity = ' \
            '"Critical" AND Variants in ({platform}) AND created >= "{date}"  AND (resolution ' \
            'is EMPTY OR resolution not in ("Cannot Reproduce",Rejected,Duplicate,"Won\'t Solve" ' \
            ')) AND "Responsible Organization" in ({res_org})'.format(project=aProject,
                                                                      platform=platform,
                                                                      date=baseline_date.strftime('%Y/%m/%d %H:%M'),
                                                                      release=release,
                                                                      res_org=responsible_organizations)

        return self.search_tickets(search)

    def get_severity_all(self, severity, release="otp-mdm9x28-2.y", aProject='TP'):
        '''
        Query for TVIP excludes the variant field
        '''
        platform = get_platform_from_release(release)
        variant_statement = '' if platform.__contains__('TVIP') else \
            ' AND Variants in ({})'.format(platform)
        responsible_organizations = get_responsible_organizations(aProject)

        search = r'project = "{project}" AND issuetype = "Problem Report (PR)" AND Severity = ' \
            '"{severity}"  AND "Responsible Organization" in ({res_org}) AND resolution is ' \
            'EMPTY{variant_statement} ORDER BY severity ASC, ' \
            'created DESC'.format(project=aProject, severity=severity,
                                  variant_statement=variant_statement,
                                  res_org=responsible_organizations)
        return self.search_tickets(search)

    def get_blocking_issues(self, aProject='TP', release="otp-mdm9x28-2.y"):
        platform = get_platform_from_release(release)
        search = r'project = "{project}" AND resolution is EMPTY and type = "Problem Report (PR)" ' \
                 r'and Variants in ({platform}) and ((Severity = Critical) or (labels = ' \
                 r'rrr_{platform_modifier}_blocker))'.format(project=aProject, platform=platform,
                                                             platform_modifier=platform.lower())
        return self.search_tickets(search)

    def update_Integrated_into(self, issue, fsc=[]):
        result = False
        ticket = self.get_ticket_raw(issue)
        custom_field_id = self.field_map['Integrated into']

        if ticket and custom_field_id in dir(ticket.fields):
            try:
                ticket.update(fields={custom_field_id: fsc})
                result = True
            except JIRAError as jira_error:
                print("ERROR: {}:{}".format(jira_error.status_code, jira_error.text))
        else:
            print("Field {} is not available for {}".format(custom_field_id, ticket))

        return result

    def get_parents(self, a_ticket: jira_ticket):
        parents = []
        if a_ticket.iParent:
            parents.append(a_ticket.iParent)
        else:
            print("{} has no owner".format(a_ticket.get_display()))
        if a_ticket.iEpic:
            parents.append(a_ticket.iEpic)
        else:
            print("{} has no Epics".format(a_ticket.get_display()))

        if a_ticket.iIssuelinks:
            print("Checking issues linked to {}".format(a_ticket.get_display()))
            for issue in a_ticket.iIssuelinks:
                link = readLink(issue)
                if link.iKey:
                    if link.iRelation == "Child of":
                        parents.append(link.iKey)
                    elif link.iRelation == "Epic Link":
                        parents.append(link.iKey)
                    else:
                        print("Ignoring \"{}\" as a parent".format(link))
                else:
                    print("issue {} could not be decoded".format(issue))
        else:
            print("Ticket {} without links".format(a_ticket.get_display()))

        return parents

    def get_descendants(self, a_ticket: jira_ticket):
        descendants = []
        if a_ticket.iSubtasks:
            descendants.extend(a_ticket.iSubtasks)
        else:
            print("{} has no subtasks".format(a_ticket.get_display()))

        if a_ticket.iIssuelinks:
            print("Checking issues linked to {}".format(a_ticket.get_display()))
            for issue in a_ticket.iIssuelinks:
                link = readLink(issue)
                if link.iKey:
                    if link.iRelation == "Parent of":
                        descendants.append(link.iKey)
                    else:
                        print("Ignoring \"{}\" as a descendent".format(link))
                else:
                    print("issue {} could not be decoded".format(issue))
        else:
            print("Ticket {} without links".format(a_ticket.get_display()))

        if a_ticket.iType == "Epic":
            print("Getting Epic links...")
            epiclinks = self.get_epic_link(a_ticket.get_display())
            if epiclinks:
                print("Epic links found!")
                descendants.extend([x.get_display() for x in epiclinks])
            else:
                print("No Epic links found!")

        return descendants

    def analyze_integrated_into(self, key, release_id, baseline_name, aParent=False, aNew=True):
        myresult = {
            'tickets_invalid_type' : None,
            'tickets_ready' : None,
            'tickets_to_review' : None,
            'tickets_to_update' : None,
            'valid_tickets' : None,
            'not_in_db' : None
        }

        if aNew:
            print("Analyzing {}".format(key))
            cr_info = self.get_ticket_info(key)
            if cr_info == [''] or not cr_info:
                print("Information of {} could not be obtained".format(key))
                myresult['not_in_db'] = key
                return myresult

            myresult['valid_tickets'] = key

            temp_ticket = jira_ticket()
            ticket_project, ticket_number = key.split('-')
            temp_ticket.set_project(ticket_project)
            temp_ticket.set_number(ticket_number)
            temp_ticket = readTicket(temp_ticket, cr_info, self)

        else:
            temp_ticket = key
            print("Analyzing {}".format(temp_ticket.get_display()))

        integrated_into = temp_ticket.get_free_string_c()
        request_type = temp_ticket.get_request_type()
        if request_type in invalid_types:
            myresult['tickets_invalid_type'] = temp_ticket
            print("Ticket type invalid: {0},{1}".format(key, request_type))
        elif not integrated_into:
            # The ticket is candidate to be updated
            temp_ticket.set_free_string_c([baseline_name])
            myresult['tickets_to_update'] = temp_ticket
            print("Ticket to be updated: {0},{1}".format(key, ""))
        elif baseline_name in integrated_into:
            # The ticket is already correct
            myresult['tickets_ready'] = temp_ticket
            print("Ticket correct: {0},{1}".format(key, integrated_into))
        elif release_id in integrated_into:
            # The ticket is candidate to be updated
            print("Ticket to be updated: {0},{1}".format(key, integrated_into))
            for n, free_string_c in enumerate(integrated_into):
                if free_string_c == release_id:
                    integrated_into[n] = baseline_name
            temp_ticket.set_free_string_c(integrated_into)
            myresult['tickets_to_update'] = temp_ticket
        elif aParent:
            # The parent will be updated
            print("Parent Ticket to be updated: {0},{1}".format(key, integrated_into))
            integrated_into.append(baseline_name)
            temp_ticket.set_free_string_c(integrated_into)
            myresult['tickets_to_update'] = temp_ticket
        else:
            # The ticket needs to be reviewed
            print("Ticket to be reviewed: {0},{1}".format(key, integrated_into))
            myresult['tickets_to_review'] = temp_ticket

        return myresult
