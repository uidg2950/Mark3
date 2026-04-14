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
# *  Filename:     job_config.py
# *
# *  Description:
# *
# *****************************************************************************
"""
import xml.etree.ElementTree as ET
from json import JSONEncoder
from posixpath import join as urljoin
from urllib.parse import urlsplit, urlunsplit

from cmlib.jenkins.config import JenkinsConfig
from cmlib.jenkins.util import generate_plugin_project
from cmlib.jenkins.parsers import parse_release_id, parse_gerrit_projects, parse_periodicity

# Static
CAUSE_ACTION = 'hudson.model.CauseAction'
MAX_TRIES = 10


class JenkinsJobConfig(JenkinsConfig):
    """ Holds the representation for config.xml """

    def __init__(self, name, jenkins_query=None):
        """

        :param name:
        :param jenkins_query:
        """
        JenkinsConfig.__init__(self, name, jenkins_query)
        self.full_url = self.jenkins_query.get_job_full_url(name)

        if not self.full_url:
            raise FileNotFoundError('Job {} cannot be found at any level!'.format(name))

        self.projects = dict()

        # Addresses
        self.config_url = urljoin(self.full_url, 'config.xml')
        self.last_successful_number_url = urljoin(self.full_url, 'lastSuccessfulBuild', 'buildNumber')
        self.last_successful_timestamp_url = urljoin(self.full_url, 'lastSuccessfulBuild', 'buildTimestamp')
        self.last_build_url = urljoin(self.full_url, 'lastBuild', 'buildNumber')

        # This contains a string to be formatted with tne build number
        self.number_full_url = urljoin(self.full_url, '{number}')
        self.number_build_json = urljoin(self.number_full_url, 'api', 'json')
        self.number_console_url = urljoin(self.number_full_url, 'consoleText')

        # Json entries
        self.base_api_json_url = self.jenkins_query.base_api_json_url
        self.job_api_json_url = urljoin(self.full_url, 'api', 'json')

        # Blue ocean entry points
        full_url_split_list = list(urlsplit(self.full_url))
        full_url_split_path = full_url_split_list[2]    # index 2 corresponds to path
        full_url_split_path = full_url_split_path.replace('/job/', '/pipelines/')
        full_url_split_list[2] = '/'.join(['blue/rest/organizations/jenkins', full_url_split_path])
        self.blue_ocean_api = urlunsplit(full_url_split_list)

        # Curl needs authentication tokens to be generated
        base_curl_url = self.jenkins_query.base_curl_url
        config_url_path = urlsplit(self.config_url).path
        self.config_curl_url = ''.join([base_curl_url, config_url_path])

        # Avoid multiple queries
        self.job_info = None    # Holds the overall job information

    def get_last_successful_build_number(self):
        """ Queries for the last successful number"""
        buildNumber = self.jenkins_query.get_plain_file(url=self.last_successful_number_url)

        return buildNumber

    def get_last_build_number(self):
        """

        :return:
        """
        buildNumber = self.jenkins_query.get_plain_file(url=self.last_build_url)

        return buildNumber

    def get_job_info(self):
        values = {}

        # Every time we query, we refresh the local info
        self.job_info = self.jenkins_query.get_json(self.job_api_json_url, values=values)

        return self.job_info

    def get_build_info(self, build_number=None, extended=False):
        """

        :param build_number:
        :param extended:
        :return:
        """
        values = {}

        build_number = build_number if build_number else self.get_last_successful_build_number()
        job_url = self.number_build_json.format(number=build_number)
        if not extended:
            values = {'tree': 'description,result,url,number,timestamp,previousBuild[number],duration,estimatedDuration'}

        return self.jenkins_query.get_json(url=job_url, values=values)

    def get_baseline(self, baseline, number=True):
        """

        :param baseline:
        :param number:
        :return:
        """
        build_number = self.get_last_build_number()
        timestamp = "0"
        found = False
        tries = 0
        while (not found) and tries < MAX_TRIES:
            info = self.get_build_info(build_number)
            if info:  # a buildNumber was found
                description = info['description']
                result = info['result']
                timestamp = info['timestamp']

                try:
                    previous_build = info['previousBuild']['number']
                except TypeError:
                    previous_build = None

                if description == baseline and result in ['SUCCESS', 'UNSTABLE', 'FAILURE']:
                    found = True
                elif description == baseline and result in ['ABORTED']:
                    found = True
                    print("WARNING: Job {} was aborted!".format(build_number))
                else:
                    tries += 1    # Incremental
                    build_number = previous_build if previous_build else "-1"
                    timestamp = "0"  # Resetting timestamp from previous builds
                    found = int(build_number) < 1

                if tries == MAX_TRIES:
                    print("WARNING: Maximum tries were reached")

            else:
                print("Job {} not found!".format(build_number))
                build_number = str(int(build_number) - 1)
                timestamp = "0" #Resetting timestamp from previous builds
                found = int(build_number) < 1

        return build_number if number else timestamp

    def get_baseline_build_number(self, baseline):
        """

        :param baseline:
        :return:
        """
        return self.get_baseline(baseline, number=True)

    def get_baseline_timestamp(self, baseline):
        """

        :param baseline:
        :return:
        """
        return self.get_baseline(baseline, number=False)

    def get_console(self, build_number):
        """

        :param build_number:
        :return:
        """
        job_url = self.number_console_url.format(number=build_number)
        return self.jenkins_query.get_plain_file(url=job_url)

    def get_release_id(self):
        """

        :return:
        """
        # Get the text-plain representation and convert it to a root element
        xml_config_txt = self.get_config_xml()
        root = ET.fromstring(xml_config_txt)
        release_id = parse_release_id(root)

        return release_id

    def get_gerrit_projects(self):
        """

        :return:
        """
        return_value = JobConfigProject()

        xml_config_txt = self.get_config_xml()
        root = ET.fromstring(xml_config_txt)

        projects_dic = parse_gerrit_projects(root)

        # Confused? this is to match the cmlib.repo.Report format
        return_value.projects = projects_dic
        self.projects = projects_dic

        return return_value

    def set_config_xml(self, config_xml):
        url = self.config_curl_url
        return self.jenkins_query.set_configuration(config_xml, url=url)

    def convert_to_gerrit_plugin(self):
        output = []
        for project_name, project in sorted(self.projects.items()):
            branches = project.revisions
            output.append(generate_plugin_project(project_name, branches))
        return output

    def get_build_stages(self, build_number):
        job_url = '/'.join([self.blue_ocean_api, 'runs/{}/nodes/'.format(build_number)])
        return self.jenkins_query.get_json(job_url)

    @property
    def color(self):
        """ Getter for color """
        info = self.job_info if self.job_info else self.get_job_info()

        return info.get('color', 'unknown')

    def get_periodicity(self):
        """ Returns the CRON schedule """
        xml_config_txt = self.get_config_xml()
        root = ET.fromstring(xml_config_txt)
        periodicity = parse_periodicity(root)

        return periodicity

    def get_build_description(self):
        """ Returns the description for the build """
        info = self.get_build_info()

        return info.get('description', '')

    def get_build_trigger(self):
        """ Returns the description for the build """
        info = self.get_build_info(extended=True)
        try:
            # There's only one cause, fetch the last and unique element
            causes = [a for a in info['actions'] if a.get('_class') == CAUSE_ACTION][-1]

            # There are two formats supported
            if 'causes' in causes:
                # This matches the Auto-trigger
                sort_description = causes['causes'][0]['shortDescription']
            else:
                # This matches the 'Triggered-by'
                sort_description = causes['shortDescription']
        except KeyError:
            sort_description = ''

        return sort_description


# Confused? this is to match the cmlib.repo.Report format
class JobConfigProject:
    """ Mirror of cmlib.repo.Report """
    def __init__(self):
        self.projects = {}


class JobConfigProjectEncoder(JSONEncoder):
    """ Serialized for JobConfigProject """
    def default(self, obj):
        if isinstance(obj, set):
            return list(obj)
        return obj.__dict__
