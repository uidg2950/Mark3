# ******************************************************************************
# *
# *   (c) 2013-2014 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:     test_case_parser.py
# *
# *   Description:  This python file provides the classes needed to parse and store
# *   the information extracted from the file failed_test_cases.txt into objects.

# *   Revision History:
# *
# *   CQ#    Author           Date          Description of Change(s)
# *   -----  -------------    ----------    ------------------------------------------
# *          E. Bernal       23/08/2016     Init version
# * TP-2842  E. Bernal       31/03/2017     Methods adaptation to Jira
# ******************************************************************************

import re
from cmlib.util import util


class test_case:
    def __init__(self):
        self.iID = None
        self.iName = None
        self.iTickets = []
        self.iFailed_steps = []

    def get_id(self):
        return self.iID

    def get_name(self):
        return self.iName

    def get_tickets(self):
        return self.iTickets

    def get_failed_steps(self):
        return self.iFailed_steps


class test_case_parser:
    def __init__(self):
        self.iFailed_test_cases_info = None

    # private methods
    def __split_tickets_from_tc_info_synergy(self, aInfoToParse):
        failed_step_remove_pattern = re.compile(r'Test step:.+\n\s+fct:.+\n\s+description:.+\n\s+reason:.+')
        ticket_split_pattern = re.compile(r'(TP_Dpk#\d{1,5}.+\n\s+Status:.+\n\s+Severity:.+\n\s+Synopsis:.+)')
        ticket_info_pattern = re.compile(
            r'TP_Dpk#(\d{1,5})\s*\n\s+Status:\s+(\w+)\s*\n\s+Severity:\s+(.+)\s*\n\s+Synopsis:\s+(.+)')

        ticket_info = re.split(failed_step_remove_pattern, aInfoToParse)
        tmp_ticket_lst = []

        for line in ticket_info:
            match = re.search(r'PR not found/related', line)
            if match:
                tmp_ticket = {'id': None, 'status': None, 'severity': None, 'synopsis': None}
                tmp_ticket_lst.append(tmp_ticket)
            else:
                match = ticket_info_pattern.search(line)
                if match:
                    line_splitted = re.split(ticket_split_pattern, line)
                    for each in line_splitted:
                        match = ticket_info_pattern.search(each)
                        if match:
                            id, status, severity, synopsis = match.groups()
                            tmp_ticket = {'id': id, 'status': status, 'severity': severity, 'synopsis': synopsis}
                            tmp_ticket_lst.append(tmp_ticket)

        return tmp_ticket_lst

    def __split_tickets_from_tc_info_jira(self, aInfoToParse):
        failed_step_remove_pattern = re.compile(r'Test step:.+\n\s+fct:.+\n\s+description:.+\n\s+reason:.+')
        ticket_split_pattern = re.compile(
            r'(TP-\d{1,5}.+\n\s+Status:.+\n\s+Priority:.+\n\s+Affects\sVersions:.+\s+Fix\sVersions:.+\s+Summary:.+)')
        ticket_info_pattern = re.compile(
            r'TP-(\d{1,5})\s*\n\s+Status:\s+(\w+)\s*\n\s+Priority:\s+(.+)\s*\n\s+Affects\sVersions:\s+(.+)\s*Fix\sVersions:\s+(.+)\s*\n\s+Summary:\s+(.+)')

        ticket_info = re.split(failed_step_remove_pattern, aInfoToParse)
        tmp_ticket_lst = []

        for line in ticket_info:
            match = re.search(r'PR not found/related', line)
            if match:
                tmp_ticket = {'id': None, 'status': None, 'priority': None, 'affects_versions': None,
                              'fix_versions': None, 'summary': None}
                tmp_ticket_lst.append(tmp_ticket)
            else:
                match = ticket_info_pattern.search(line)
                if match:
                    line_splitted = re.split(ticket_split_pattern, line)
                    for each in line_splitted:
                        match = ticket_info_pattern.search(each)
                        if match:
                            id, status, priority, affects_versions, fix_versions, summary = match.groups()
                            tmp_ticket = {'id': id, 'status': status, 'priority': priority,
                                          'affects_versions': affects_versions, 'fix_versions': fix_versions,
                                          'summary': summary}
                            tmp_ticket_lst.append(tmp_ticket)

        return tmp_ticket_lst

    def __split_failed_steps_from_tc_info_synergy(self, aInfoToParse):
        ticket_remove_pattern = re.compile(r'TP_Dpk#\d{1,5}.+\n\s+Status:.+\n\s+Severity:.+\n\s+Synopsis:.+|PR.+')
        failed_step_split_pattern = re.compile(r'(Test step:.+\n\s+fct:.+\n\s+description:.+\n\s+reason:.+)')
        failed_step_info_pattern = re.compile(r'Test step:\s*(.+)\s*\n\s+fct:\s*(.+)\s*\n\s+description:\s*(.+)\s*\n\s+reason:\s*(.+)')

        steps_info = re.split(ticket_remove_pattern, aInfoToParse)
        tmp_failed_step_lst = []

        for line in steps_info:
            match = re.search(failed_step_info_pattern, line)
            if match:
                line_splitted = re.split(failed_step_split_pattern, line)
                for each in line_splitted:
                    match = re.search(failed_step_info_pattern, each)
                    if match:
                        fct, description, reason = match.groups()
                        tmp_failed_step = {'function': fct, 'description': description, 'reason': reason}
                        tmp_failed_step_lst.append(tmp_failed_step)

        return tmp_failed_step_lst

    def __split_failed_steps_from_tc_info_jira(self, aInfoToParse):
        ticket_remove_pattern = re.compile(
            r'TP-\d{1,5}.+\n\s+Status:.+\n\s+Priority:.+\n\s+Affects\sVersions:.+\s+Fix\sVersions:.+\s+Summary:.+|PR.+')
        failed_step_split_pattern = re.compile(r'(Test step:.+\n\s+fct:.+\n\s+description:.+\n\s+reason:.+)')
        failed_step_info_pattern = re.compile(r'Test step:\s*(.+)\s*\n\s+fct:\s*(.+)\s*\n\s+description:\s*(.+)\s*\n\s+reason:\s*(.+)')

        steps_info = re.split(ticket_remove_pattern, aInfoToParse)
        tmp_failed_step_lst = []

        for line in steps_info:
            match = re.search(failed_step_info_pattern, line)
            if match:
                line_splitted = re.split(failed_step_split_pattern, line)
                for each in line_splitted:
                    match = re.search(failed_step_info_pattern, each)
                    if match:
                        step, fct, description, reason = match.groups()
                        tmp_failed_step = {'step': step, 'function': fct, 'description': description, 'reason': reason}
                        tmp_failed_step_lst.append(tmp_failed_step)

        return tmp_failed_step_lst

    # Utilities
    def generate_tickets_text_synergy(self, obj_test_case):
        if obj_test_case:
            open_tickets_text = ''
            tickets_to_be_submitted_text = ''
            text_output = []

            for each_obj in obj_test_case:
                id = each_obj.get_id()
                name = each_obj.get_name()
                tickets = each_obj.get_tickets()
                if tickets[0]['id']:
                    tc_output = r'[{}] {}'.format(id, name)
                    open_tickets_text += (tc_output + util.end_line)
                    for each in tickets:
                        id = each['id']
                        status = each['status']
                        severity = each['severity']
                        synopsis = each['synopsis']
                        ticket_output = util.pr_output_notification_synergy.format(id, synopsis, status, severity)
                        open_tickets_text += ticket_output
                    open_tickets_text += util.end_line
                else:
                    tc_output = r'[{}] {}'.format(id, name)
                    tickets_to_be_submitted_text += (tc_output + util.end_line)

            text_output.append(open_tickets_text)
            text_output.append(tickets_to_be_submitted_text)
            return text_output
        else:
            return None

    def generate_tickets_text_jira(self, obj_test_case):
        if obj_test_case:
            open_tickets_text = ''
            tickets_to_be_submitted_text = ''
            text_output = []

            for each_obj in obj_test_case:
                id = each_obj.get_id()
                name = each_obj.get_name()
                tickets = each_obj.get_tickets()
                if tickets[0]['id']:
                    tc_output = r'[{}] {}'.format(id, name)
                    open_tickets_text += (tc_output + util.end_line)
                    for each in tickets:
                        id = each['id']
                        status = each['status']
                        priority = each['priority']
                        affects_versions = each['affects_versions']
                        fix_versions = each['fix_versions']
                        summary = each['summary']
                        ticket_output = util.pr_output_notification_jira.format(id, summary, status, priority,
                                                                                affects_versions, fix_versions)
                        open_tickets_text += ticket_output
                    open_tickets_text += util.end_line
                else:
                    tc_output = r'[{}] {}'.format(id, name)
                    tickets_to_be_submitted_text += (tc_output + util.end_line)

            text_output.append(open_tickets_text)
            text_output.append(tickets_to_be_submitted_text)
            return text_output
        else:
            return None

    def generate_steps_text(self, obj_test_case):
        if obj_test_case:
            text_output = ''

            for each_obj in obj_test_case:
                id = each_obj.get_id()
                name = each_obj.get_name()
                steps = each_obj.get_failed_steps()
                tc_output = r'[{}] {}'.format(id, name)
                text_output += (tc_output + util.end_line)
                for each in steps:
                    step = each['step']
                    function = each['function']
                    description = each['description']
                    reason = each['reason']
                    step_output = util.step_output.format(step, function, description, reason)
                    text_output += step_output
                text_output += util.end_line
            return text_output
        else:
            return None

    # Parsers
    def split_info_into_tc_objects_synergy(self, test_case_info):
        if test_case_info:
            self.iFailed_test_cases_info = test_case_info
            tc_split_pattern = re.compile(r'(\[.+\].+-\s*execution\s*no.\s*\d*)')
            tc_id_name_pattern = re.compile(r'\[(.+)\](.+)-\s*execution\s*no.\s*\d*')

            tc_info_lines = re.split(tc_split_pattern, test_case_info)
            tmp_tc_lst = []

            for line_number, line in enumerate(tc_info_lines):
                match = tc_id_name_pattern.search(line)
                if match:
                    tmp_tc = test_case()
                    id, name = match.groups()
                    tmp_tc.iID = id
                    tmp_tc.iName = name
                    tmp_tc.iTickets = self.__split_tickets_from_tc_info_synergy(tc_info_lines[line_number + 1])
                    tmp_tc.iFailed_steps = self.__split_failed_steps_from_tc_info_synergy(
                        tc_info_lines[line_number + 1])
                    tmp_tc_lst.append(tmp_tc)

            return tmp_tc_lst
        else:
            return None

    def split_info_into_tc_objects_jira(self, test_case_info):
        if test_case_info:
            self.iFailed_test_cases_info = test_case_info
            tc_split_pattern = re.compile(r'(\[.+\].+-\s*execution\s*no.\s*\d*)')
            tc_id_name_pattern = re.compile(r'\[(.+)\](.+)-\s*execution\s*no.\s*\d*')

            tc_info_lines = re.split(tc_split_pattern, test_case_info)
            tmp_tc_lst = []

            for line_number, line in enumerate(tc_info_lines):
                match = tc_id_name_pattern.search(line)
                if match:
                    tmp_tc = test_case()
                    id, name = match.groups()
                    tmp_tc.iID = id
                    tmp_tc.iName = name
                    tmp_tc.iTickets = self.__split_tickets_from_tc_info_jira(tc_info_lines[line_number + 1])
                    tmp_tc.iFailed_steps = self.__split_failed_steps_from_tc_info_jira(tc_info_lines[line_number + 1])
                    tmp_tc_lst.append(tmp_tc)

            return tmp_tc_lst
        else:
            return None