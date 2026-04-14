#!/usr/bin/python
""" ********************************************************************************************
# *
# * (c) 2022-2023 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     confluence_fermi_packages_traker.py
# *
# * Description:  The purpose of this script is to create a page that tracks current continental
# *               packages used by fermi lines and get information about them, another page
# *               that does the same for Opensource packages, another for the host packages and
# *               another for the toolchain packages.
# *
# *
# ********************************************************************************************
"""

from cmlib.confluence.cm_packages import HEADER_CONTI_PKGS, ROW_TEMPLATE_CONTI_PKGS
from cmlib.confluence.cm_packages import HEADER_OSS_PKGS, ROW_TEMPLATE_OSS_PKGS
from cmlib.confluence.util import write_artifactory
from cmlib.gerrit.command import GerritCommand
from cmlib.gerrit.util import get_owners
from cmlib.documents.package_owner_report import exclude_uuid
from cmlib.django.query import DjangoQuery
from cmlib.util.util import FERMI_MAINLINES, COMMIT_HASH_PATTERN, debug, header, header2, warning
from cmlib.util.util import FERMI_HOSTS, FERMI_TOOLCHAINS
from cmlib.util.util import gerrit_url, html_template, confluence_css_style
from cmlib.util.html import get_ul_from_list, generate_hyperlink

CONTI_PAGE_NAME = "Continental Packages"
OSS_PAGE_NAME = "Opensource Packages"
HOST_PAGE_NAME = "Host Packages"
TOOLCHAIN_PAGE_NAME = "Toolchain Packages"
PARENT_NAME = "Configuration Management"

class Package:
    """ Basic Fermi package """

    def __init__(self, name, description=''):
        """
        @param name: str, name of the package, e.g. opensource/apparmor
        @description: str, what the package does
        """
        self.name = name
        self.description = description
        self.versions = []

    def read_description(self, gerrit_command):
        """
        Reads package description from gerrit
        @gerrit_command: GerritCommand object
        """
        description = gerrit_command.get_description(self.name)
        description = description.replace(">", "&gt;")
        description = description.replace("<", "&lt;")
        if not description:
            description = "NOT AVAILABLE OR EMPTY"
        self.description = description

    def append_version(self, version):
        """
        @param version: str, version value to be added for the package
        """
        if version and version not in self.versions:
            self.versions.append(version)
            self.versions = sorted(self.versions)

    def get_versions_ul(self):
        """
        :return: str
        creats html code for unoredered list of the versions of the package
        """
        versions = get_ul_from_list(self.versions)
        return versions

    def get_table_row(self):
        """
        :return: str
        creates html code for the corresponding confluence table
        """
        return ROW_TEMPLATE_OSS_PKGS.format(package=self.name, description=self.description, \
            versions=self.get_versions_ul())

    def __lt__(self, other):
        """ Sort based on the name of the package """
        return self.name < other.name

    def __le__(self, other):
        """ Sort based on the name of the package """
        return self.name <= other.name

    def __eq__(self, other):
        """ Sort based on the name of the package """
        return self.name == other.name

    def __ne__(self, other):
        """ Sort based on the name of the package """
        return self.name != other.name

    def __gt__(self, other):
        """ Sort based on the name of the package """
        return self.name > other.name

    def __ge__(self, other):
        """ Sort based on the name of the package """
        return self.name >= other.name

#Class Package

class ContiPackage(Package):
    """Continental Package """

    def __init__(self, name, description=''):
        super().__init__(name, description)
        self.link = "{}/#/admin/projects/{},branches".format(gerrit_url, name)
        self.owners = []

    def read_owners(self, gerrit_command):
        """
        Reads package owners from gerrit
        @param gerrit_command: GerritCommand object
        """
        owners = get_owners(gerrit_command, self.name, exclude_uuid)
        if not owners:
            self.owners = ["OWNERS NOT FOUND"]
        else:
            self.owners = sorted([x.name for x in owners])

    def get_owners_ul(self):
        """
        :return: str
        creates html code for unoredered list of the owners of the package
        """
        owners = get_ul_from_list(self.owners)
        return owners

    def get_table_row(self):
        """
        :return: str
        creates html code for the corresponding confluence table
        """
        return ROW_TEMPLATE_CONTI_PKGS.format(package=self.name, \
            link=generate_hyperlink(self.link), description=self.description, \
            owners=self.get_owners_ul())
#class ContiPackage

def update_package_version(a_list, name, version):
    """
    Locates object in list with given name and appends the given version
    @param a_list: list
    @param name: str  package name
    @param version: str version to append
    """
    for pos, a_package in enumerate(a_list):
        if a_package.name == name:
            a_list[pos].append_version(version)

def write_to_confluence(rows, page_name, parent=''):
    """
    Writes information to confluence

    @param rows: list rows from table to be published
    @param page_name: str page to be published
    @param parent: str parent of the page to be published.
    """
    debug("Writing to Confluence")
    if not parent:
        parent = PARENT_NAME

    if not page_name:
        warning("No page specified! Not publishing!")
    else:
        page_header = HEADER_CONTI_PKGS if page_name == CONTI_PAGE_NAME else HEADER_OSS_PKGS
        html_content = html_template.format(header=page_header, rows=rows, \
            style=confluence_css_style)
        write_artifactory(page_name, html_content)

def publish_to_confluence(a_list, page_name=''):
    """
    Publish a list of packages to confluence
    @param a_list: list packages to be published to confluence
    @param page_name: Confluence page to be updated
    """
    if page_name:
        tr_lines = ""

        for a_package in sorted(a_list):
            tr_lines += a_package.get_table_row()

        write_to_confluence(tr_lines, page_name, PARENT_NAME)
    else:
        print("Page name not specified. Skipping!")

def add_update_package(name='', version='', gerrit_command=None, package_list=[],
                       conti_object=False):
    """
    Adds a package to package_list if not included already,
    otherwise will append the version for the package.
    @param name: str name of the package to be verified
    @param version: str version of the package to be added.
    @param gerrit_command: object of class GerritCommand
    @param package_list: list of packages to be appended/updated
    :return: list package_list updated
    """
    if name and version and gerrit_command:
        if name not in [pkg.name for pkg in package_list]:
            #New package
            if conti_object:
                a_package = ContiPackage(name)
                #read package owners
                a_package.read_owners(gerrit_command)
            else:
                a_package = Package(name)
            #getting description of package
            a_package.read_description(gerrit_command)
            a_package.append_version(version)
            package_list.append(a_package)
            print("Added: {}".format(a_package.name))
        else:
            update_package_version(package_list, name, version)
    else:
        print("Missing name or version or gerrit_command: {}, {}, {}".format(name, version, \
            gerrit_command))

    return package_list

def main():
    """main function"""
    os_packages = []        #Store the OpenSource packages
    conti_packages = []     #Store Continental and 3rd party packages
    host_packages = []      #Store the host packages
    toolchain_packages = [] #Store the toolchain packages

    gerrit_command = GerritCommand()
    with DjangoQuery() as query:
        entries = query.send_get()

    filter_txt = 'Filtering {} with version {} as not used in Fermi Releases, Hosts nor Toolchains'
    # Iterate based in the name of project
    for entry in sorted(entries, key=lambda e: e.project, reverse=True):
        name = entry.project
        version = entry.revision
        releases = entry.releases

        if COMMIT_HASH_PATTERN.match(version):
            print('Filtering: p:{} v:{}'.format(name, version))
            continue

        found = False
        for release in releases:
            debug("{} with version {} to be analyzed for {}.".format(name, \
                version, release))
            if release in FERMI_MAINLINES:
                found = True
                if "opensource" in name.lower():
                    debug("Package {} is an opensource package".format(name))
                    os_packages = add_update_package(name, version, gerrit_command, os_packages)
                else:
                    debug("Package {} is a Continental package".format(name))
                    conti_packages = add_update_package(name, version, gerrit_command,
                                                        conti_packages, conti_object=True)
                break
            if release in FERMI_HOSTS:
                found = True
                debug("Package {} is a host package".format(name))
                host_packages = add_update_package(name, version, gerrit_command, host_packages)
            if release in FERMI_TOOLCHAINS:
                found = True
                debug("Package {} is a toolchain package".format(name))
                toolchain_packages = add_update_package(name, version, gerrit_command,
                                                        toolchain_packages)

        #End for release

        if not found:
            print(filter_txt.format(name, version))
    #End for entries

    header("Results")
    header2("Conti Packages")
    publish_to_confluence(conti_packages, CONTI_PAGE_NAME)

    header2("Open Source Packages")
    publish_to_confluence(os_packages, OSS_PAGE_NAME)

    header2("Host Packages")
    publish_to_confluence(host_packages, HOST_PAGE_NAME)

    header2("Toolchain Packages")
    publish_to_confluence(toolchain_packages, TOOLCHAIN_PAGE_NAME)
#End main

if __name__ == "__main__":
    main()
