#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2016 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:
# *
# *
# * Description:
# *
# *****************************************************************************
"""
from cmlib.repo.remote import Remote
from cmlib.repo.default import Default
from cmlib.repo.project import Project


class Manifest:
    """

    """
    def __init__(self, tree, name, branch):
        """

        :param tree:
        :param name:
        :param branch:
        """
        self.tree = tree
        self.name = name
        self.branch = branch
        self.remote = None
        self.default = None
        self.projects = dict()

    def parse_manifest(self):
        """

        :return:
        """
        self.remote = self.parse_remote()
        self.default = self.parse_default()
        self.projects = self.parse_projects()

        # We add the manifest itself as a project
        manifest_project = Project(self.name, self.branch)
        self.projects.update({self.name: [manifest_project]})

    def parse_remote(self):
        """

        :return:
        """
        root = self.tree.getroot()
        remote_obj = Remote()
        for child in root.iter('remote'):
            for key, value in child.attrib.items():
                setattr(remote_obj, key, value)

        return remote_obj

    def parse_default(self):
        """

        :return:
        """
        root = self.tree.getroot()
        default_obj = Default()
        for child in root.iter('default'):
            for key, value in child.attrib.items():
                setattr(default_obj, key, value)

        return default_obj

    def parse_projects(self):
        """

        :return:
        """
        projects_dict = dict()
        root = self.tree.getroot()

        # All elements with an associated path= attribute are considered as a project
        # For help in regards XPath syntax:
        # https://docs.python.org/3/library/xml.etree.elementtree.html#supported-xpath-syntax
        for project in root.findall('*[@path]'):
            project_obj = Project()
            name = project.attrib['name']
            # We make an exception for manifests with 'refs/heads' listed directly in the manifest
            # convert them directly to the branch reference, this makes the repo trigger happy and
            # we can actually catch the changes; nobody pushes to refs/for/mater/refs/heads/master
            revision = project.attrib.get('revision', 'master')
            if 'refs/heads/' in revision:
                # You're brave to directly modifying the manifest dictionary
                project.attrib['revision'] = revision.replace('refs/heads/', '')

            for key, value in project.attrib.items():
                setattr(project_obj, key, value)

            if name in projects_dict:
                projects_dict[name].append(project_obj)
            else:
                projects_dict.update({name: [project_obj]})

        return projects_dict

    def add_projects(self, new_projects):
        """

        :param new_projects:
        """
        self.projects.update(new_projects)

    def remove_project(self, project_name):
        """

        :param project_name:
        :return:
        """
        del self.projects[project_name]

    def __lt__(self, other):
        return len(self.branch) < len(other.branch)

    def __le__(self, other):
        return len(self.branch) <= len(other.branch)

    def __eq__(self, other):
        return len(self.branch) == len(other.branch)

    def __ne__(self, other):
        return len(self.branch) != len(other.branch)

    def __gt__(self, other):
        return len(self.branch) > len(other.branch)

    def __ge__(self, other):
        return len(self.branch) >= len(other.branch)

    def __enter__(self):
        self.parse_manifest()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        del self.tree
        return self

    def __str__(self):
        """compute the "informal" string representation of an object.

        :return:
        """
        header = '---{0}:\n'.format(self.__class__)
        string = [None if att.startswith('_') else att for att in dir(self)]
        string = sorted(filter(None, string), key=lambda attr: len(attr))
        string = ['{0}: {1}'.format(att, getattr(self, att)) for att in string]

        return header + '\n'.join(string) + '\n'
