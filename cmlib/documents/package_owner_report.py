#!/usr/bin/python
"""
# *****************************************************************************
# *
# *  (c) 2016-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename:  documents/package_owner_report.py
# *
# *  Description:
# *
# ******************************************************************************
"""
import re
import urllib
from enum import Enum

from cmlib.confluence import CONFLUENCE_URL
from cmlib.documents.document import Document
from cmlib.gerrit.command import GerritCommand
from cmlib.gerrit.util import get_owners
from cmlib.notification.notify import ReportNotification
from cmlib.util import util

DEFAULT_REVISION = '-'


# Manually maintained list of uuids
UUID_MAP = {
    '098b01eafa9a2ece2e29838264a0fb6c5dfa4e47': 'aivc_integration',
    '0acfa941bd7d8275f985da83909950684e5647e2': 'dev-navigation',
    '3ca95b1b5e30785e7042044ac0f01ac09a10c0cf': 'dev-tcam',
    'c78109f49f93fcf115bd5bd3175177228f6be26a': 'drt-lego',
    '721674c67f3f1adc8afda4bfce58e06c93514d6a': 'Ford_G3_Integrators',
    'f37e1f185eaa3e15372bc8810d5ed323adb55ee0': 'int-gm',
    '8d85f4a1584adefe43143aee0c807eee812ceb7b': 'po-aivc',
    '34b6dcccc6ca80e6839953797701544a90f9e5bc': 'po-bsrf',
    '68840ca66ab31849ed164c11093803227d2bb306': 'po-conn-buildmanager',
    '2ae318c48205b32f407e37061d1154984e479649': 'po-cwang',
    '692afb51335a463964d1687d6167e037b478240a': 'po-hmcgen2',
    '33da5d71e31c25a35889e00d826421838214f50a': 'po-mbiswal',
    '19b6b630999fa1044fc6f76ea09ba5ab6ef5ed18': 'po-oip-media',
    '9dfa7786030e00af813b4e7d2cee35ecf6fb33a1': 'po-ramses-r4r-demo',
    '3bec2a2f161344d90047294689b5c25b54f00016': 'po-soc-bsrf',
    '5513521aaba568af59c7b7928cbaec4f9bc4d895': 'po-subaru-t19plus',
    'fc47279fba2ff7af99b14ff2a6da2796a3ffab3f': 'po-toyota-gdcm',
    '92bb0f6285688e36560717121bdfb1cce5daf56d': 'po-youli',
    '0a320bc581c901a2601d099aee3bab4aaf826a99': 'si-gm',
    'e26441c1d32ded0e9904c6723b685ed3e284fa0f': 'SI-toyota-gdcm',
    '48fd30f0271f09acfc8b3ff0d32a1280780d227e': 'aivc_fota',
}


def exclude_uuid(uuid=None):
    """

    :param uuid: hash mapped to a user
    :return:
    """
    return_value = None
    if uuid and re.match('^user', uuid):
        print('INFO: exclude user entry for: {}'.format(uuid))
    elif uuid in UUID_MAP:
        print('INFO: exclude group {}'.format(UUID_MAP.get(uuid)))
    else:
        return_value = uuid

    return return_value


def report_deviations(report_document, send_to):
    """ Notifies by email if a project does not meet the Ownership standard

    @param report_document: holds the report object with the repositories data
    @param send_to: email address to notify

    """
    # Check for unmatched projects:
    unmatched_message_list = []
    unmatched_text_format = '\t{project}\t{status}'
    for project, owners in report_document.data.items():
        if re.match('opensource', project):
            print("Skip '{}' from being notified".format(project))
        elif owners in [PermissionsErrors.UNKNOWN, PermissionsErrors.FORBIDDEN]:
            unmatched_text = unmatched_text_format.format(status=owners, project=project)
            unmatched_message_list.append(unmatched_text)

    if unmatched_message_list:
        util.header2('Report unmatched revision')
        report_path = "ci_report.txt"
        with open(report_path, 'w') as report:
            report.write('Unmatched CI projects!!!\n\n')
            for line in unmatched_message_list:
                report.write(line + '\n')
            report.write('\n\nGo to the main definition of jobs to fix this')
            report.write('\n\t{}/display/TP/Package+Owners'.format(CONFLUENCE_URL))

        user = util.email_defaults['build_user']
        email = util.email_defaults['build_user_email']
        subject = "WARNING: unmatched projects found in PO definition"
        notification = ReportNotification(user, email, send_to, report_path, subject)
        print(notification)
        notification.send()


class PermissionsErrors(Enum):
    """ Holds the known states of error codes """
    UNKNOWN = 'Unknown'
    FORBIDDEN = 'No permissions'


class OwnerReportDocument(Document):
    """ Holds the HTML Ownership representation of a manifest dictionary """
    BODY_TEMPLATE = ''' <div style="width: 100.0%;padding-top: 10.0px;">
        <table>
            <thead>
              <tr>
                {th_rows}
              </tr>
            </thead>
            <tbody>
                {td_rows}
            </tbody>
        </table>
    </div>'''
    ROW_TEMPLATE = r'<tr class="{odd}">{td}</tr>'
    DATA_CELL_TEMPLATE = '<td>{}</td>'
    TH_TEMPLATE = '<th style="color: white;">{}</th>'

    """ Holds the relationship document from package to owner """

    def __init__(self, template, manifest_report):
        """

        :param template:
        :param manifest_report:
        :return:
        """
        self.manifest_report = manifest_report
        self.data = dict()
        # Caches
        self.uuid_cache = dict()
        self.uuids_by_package_cache = dict()
        self.members_per_group_cache = {}
        # Format
        self.key = 'Package'
        self.columns = ['Owner', 'Members']
        self.is_odd = False

        # SCM handler
        self.gerrit_command = GerritCommand()

        # Load the data cache
        self.load_data()

        Document.__init__(self, template, "Manifest Report")

    def load_data(self):
        """ Based on the manifest_report queries for owners and stores them in cache

        @return:
        """
        for package in self.manifest_report.rows[:]:
            util.header2(package)
            package_owners, _ = self.calculate_owners_per_package(package)
            self.data.update({package: package_owners})

    def insert_table(self):
        """ Converts the object data into an HTML page """
        columns = self.columns[:]
        # Format
        columns.insert(0, self.key)
        th_rows = '\n'.join(self.TH_TEMPLATE.format(c) for c in columns)
        td_rows = ''

        # Iterate in Packages
        rows = self.manifest_report.rows[:]
        for package in rows:
            is_odd = self.switch_odd()
            td_line = self.DATA_CELL_TEMPLATE.format(package)

            package_owners, group_members_str = self.calculate_owners_per_package(package)

            # Print package owner along with members
            td_line += self.DATA_CELL_TEMPLATE.format(package_owners)
            td_line += self.DATA_CELL_TEMPLATE.format(group_members_str)
            td_rows += self.ROW_TEMPLATE.format(td=td_line, odd=is_odd)

        self.html_results = self.BODY_TEMPLATE.format(td_rows=td_rows, th_rows=th_rows)
        self.insert_text(self.table_insert_point, self.html_results)

    def switch_odd(self) -> str:
        """

        :return:
        """
        is_odd = "odd" if self.is_odd else ""
        self.is_odd = not self.is_odd
        return is_odd

    def get_cached_group(self, handler, uuid):
        """ Return group information based on uuid """
        if uuid in self.uuid_cache:
            group_info = self.uuid_cache.get(uuid)
        else:
            group_info = handler.get_group(uuid)
            self.uuid_cache.update({uuid: group_info})

        return group_info

    def get_member_list(self, group_info_list):
        """ Given a group info extract the members in a str format """
        members = []
        for group_info in group_info_list:
            for member in self.members_per_group_cache[group_info]:
                if member.name != 'TelPlatTesting 07_TQ_FA':
                    members.append(member.name)

        # Remove duplicates
        members = set(members)

        # Convert to str
        members = '\n'.join('<li>{}</li>'.format(m) for m in sorted(members))

        return members

    def calculate_owners_per_package(self, package):
        """ Given a package name get its group owners along with the members """
        group_info_list = []
        package_owners = PermissionsErrors.UNKNOWN
        group_members_str = ''

        if package not in self.uuids_by_package_cache:
            uuids_by_package = get_owners(self.gerrit_command, package, exclude_uuid, False)
            self.uuids_by_package_cache[package] = uuids_by_package

        try:
            uuids = self.uuids_by_package_cache[package]
            # This happens in two stages
            for uuid in uuids:
                # 1) Calculate the group information based in an uuid
                group_info = self.get_cached_group(self.gerrit_command, uuid)
                group_name = group_info.name

                # 2) Translate the group information in members
                if group_name not in self.members_per_group_cache:
                    group_members = self.gerrit_command.get_group_members(uuid)
                    self.members_per_group_cache.update({group_name: group_members})
                else:
                    print("'{}' already cached".format(group_info.name))

                # Add for lookup
                group_info_list.append(group_name)

        except urllib.error.HTTPError:
            print('ERROR: unable to query group {}'.format(','.join(uuids)))
            package_owners = PermissionsErrors.FORBIDDEN

        if uuids:
            # Surround the list with lists
            package_owners = '\n'.join('<li>{}</li>'.format(_) for _ in group_info_list)
            package_owners = '<ul>' + package_owners + '</ul>'

            group_members_str = self.get_member_list(group_info_list)
            group_members_str = '<ul>' + group_members_str + '</ul>'

        return package_owners, group_members_str


class OwnerReportByGroupDocument(OwnerReportDocument):
    """ Holds the HTML Ownership representation of a manifest dictionary """

    def __init__(self, template, manifest_report):
        """

        :param template:
        :param manifest_report:
        :return:
        """
        OwnerReportDocument.__init__(self, template, manifest_report)

        # Overwrite the columns locations
        self.key = 'Owner'
        self.columns = ['Count', 'Package']

    def insert_table(self):
        """ Converts the object data into an HTML page """
        columns = self.columns[:]
        # Format
        columns.insert(0, self.key)
        th_rows = '\n'.join(self.TH_TEMPLATE.format(c) for c in columns)
        td_rows = ''

        # Iterate in Packages
        for uuid, group_info in self.uuid_cache.items():
            # Retrieve data
            group_name = group_info.name
            packages = [p for p, uuids in self.uuids_by_package_cache.items() if uuid in uuids]
            packages_ul = ''.join(sorted('<li>{}</li>'.format(p) for p in packages))
            packages_ul = '<ul>' + packages_ul + '</ul>'

            # Format
            is_odd = self.switch_odd()
            td_line = self.DATA_CELL_TEMPLATE.format(group_name)
            td_line += self.DATA_CELL_TEMPLATE.format(len(packages))
            td_line += self.DATA_CELL_TEMPLATE.format(packages_ul)
            td_rows += self.ROW_TEMPLATE.format(td=td_line, odd=is_odd)

        self.html_results = self.BODY_TEMPLATE.format(td_rows=td_rows, th_rows=th_rows)
        self.insert_text(self.table_insert_point, self.html_results)
