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
# * Filename: confluence_yocto_packages.py
# *
# * Description: Registers and compares the packages compiled by qualcomm and conti
# *
# *****************************************************************************
"""
import os
import tempfile
import zipfile
from collections import namedtuple
from json import JSONEncoder
from urllib.request import urlretrieve

from cmlib.confluence.util import write_confluence
from cmlib.confluence.yocto_packages import HEADER, ROW_TEMPLATE
from cmlib.jenkins.query import JenkinsAPI
from cmlib.util.util import header2, html_template, confluence_css_style

# Transition from CSV to Object
Package = namedtuple('Package', ['name', 'compiler', 'version'])


class Encoder(JSONEncoder):
    """ Serialized for set """

    def default(self, o):
        if isinstance(o, set):
            return ' '.join(o)
        return o.__dict__


def parse_packages_from_manifests(manifests: list):
    """ Given a yocto manifest file extract its components in a dictionary

    @param manifests: List of manifest text files paths
    @return: A dictionary mapping the project with its versions summarized
    """
    packages = dict()
    for manifest in manifests:
        with open(manifest) as manifest_file:
            for line in manifest_file.readlines():
                package = Package(*line.split())

                if package.name not in packages:
                    packages.update({package.name: set()})

                version = '{} ({})'.format(package.version, package.compiler)
                packages[package.name].add(version)

    return packages


def find_manifest_files(tmp_dir):
    """ Given a search directory walk it to find manifest files

    Search for files ending with 'manifest' that are installed in the target

    @param tmp_dir: Search path
    @return: List of files matching the manifest criteria
    """
    manifests = []
    for root, _, files in os.walk(tmp_dir):
        for filename in filter(lambda x: x.endswith('manifest') and 'image' in x, files):
            file_path = os.path.join(root, filename)
            manifests.append(file_path)

    return manifests


def get_packages(projects):
    """ Retrieve the projects along with its architecture based on a project list

    @param projects: dict of jenkins jobs with the artifacts
    @return: A dictionary with package name and compiler used
    """
    packages = dict()

    for project, artifacts in projects.items():
        with JenkinsAPI(job_base_name=project) as jenkins_query:
            job_url = jenkins_query.job_map[project][-1].get('url')

        with tempfile.TemporaryDirectory(suffix=project) as tmp_dir:
            for artifact in artifacts:
                download_url = '/'.join([job_url, 'lastSuccessfulBuild', 'artifact', artifact])
                download_path = os.path.join(tmp_dir, artifact)
                extract_path, _ = os.path.splitext(artifact)
                extract_path = os.path.join(tmp_dir, extract_path)
                urlretrieve(download_url, download_path)
                with zipfile.ZipFile(download_path, 'r') as zip_file:
                    zip_file.extractall(extract_path)

            manifests = find_manifest_files(tmp_dir)
            packages = parse_packages_from_manifests(manifests)

    return packages


def main():
    """ Entry Point """
    header2('Calculate projects')
    projects = dict(CAF_MIRROR=['sa415m-le-1-7.zip', 'sa515m-le-2-0.zip'])
    packages = get_packages(projects)

    header2('Writing to confluence')
    lines = ""
    for name, version in sorted(packages.items()):
        my_args = {
            'name': name,
            'version': '<br />'.join(version),
        }
        lines += ROW_TEMPLATE.format(**my_args)

    confluence_page = 'Qualcomm Vanilla Packages'
    html_content = html_template.format(header=HEADER, rows=lines, style=confluence_css_style)
    write_confluence(confluence_page, html_content)


if __name__ == '__main__':
    main()
