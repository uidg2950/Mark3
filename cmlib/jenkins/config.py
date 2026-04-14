#!/usr/bin/python
"""
# *****************************************************************************
# *
# *  (c) 2018-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename:     jenkins/config.py
# *
# *  Description:  class to store configs
# *
# *****************************************************************************
"""
from cmlib.jenkins.query import JenkinsAPI
from cmlib.object import TelematicsObject
from cmlib.util import sanitize


class JenkinsConfig(TelematicsObject):

    def __init__(self, name, jenkins_query):
        """

        :param jenkins_query:
        """
        self.name = sanitize.sanitizeString(name)
        self.jenkins_query = jenkins_query if jenkins_query else JenkinsAPI()
        self.config_url = None
        self.base_api_json_url = None

        # XML representation
        self.xml_config_txt = None

    def get_config_xml(self, force=False):
        '''z

        :rtype: str
        :return:
        '''
        if self.xml_config_txt and not force:
            xml_file = self.xml_config_txt
        else:
            xml_file = self.jenkins_query.get_plain_file(url=self.config_url)
            self.xml_config_txt = xml_file

        return xml_file

    def get_description(self, tree=None):
        """ Retrieves the json data for the configuration

        @param tree: Discriminates everything but this information
        @return:
        """

        url = self.base_api_json_url
        values = dict(pretty="true")

        if tree:
            values.update({'tree': tree})

        return self.jenkins_query.get_json(url=url, values=values)
