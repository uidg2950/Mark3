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
# *  Filename:     node_config.py
# *
# *  Description:  stores node configs
# *
# *****************************************************************************
"""
from posixpath import join as urljoin

from cmlib.jenkins.config import JenkinsConfig


class JenkinsNodeConfig(JenkinsConfig):
    """ Holds the attributes for a jenkins node """

    def __init__(self, name, jenkins_query=None):
        """

        :param name:
        :param jenkins_query:
        """
        JenkinsConfig.__init__(self, name, jenkins_query)
        self.full_url = '/'.join([self.jenkins_query.base_url, 'computer', name])

        if not self.full_url:
            raise FileNotFoundError('Node {} cannot be found at any level!'.format(name))

        # Addresses
        self.config_url = urljoin(self.full_url, 'config.xml')

        # Json entries
        self.base_api_json_url = '/'.join([self.full_url, 'api', 'json'])

        # loadStatistics entries
        self.statistics_api_json_url = '/'.join([self.full_url, 'loadStatistics', 'api', 'json'])

        # Dictionary for all values
        self.statistics = self.get_statistics()

        self._num_executors = None
        self._assigned_labels = None

    @property
    def num_executors(self):
        """ Getter for num_executors """
        if not self._num_executors:
            self._num_executors = self.get_description(tree='numExecutors')['numExecutors']
        return self._num_executors

    @property
    def assigned_labels(self):
        """ Getter for assigned_labels """
        if not self._assigned_labels:
            assigned_labels = self.get_description(tree='assignedLabels[name]')['assignedLabels']
            self._assigned_labels = set(label['name'] for label in assigned_labels)
        return self._assigned_labels

    def get_statistics(self):
        """

        :return:
        """
        url = self.statistics_api_json_url
        values = dict(pretty="true", depth=2)

        return self.jenkins_query.get_json(url=url, values=values)


class JenkinsLabelConfig(JenkinsConfig):
    """ Holds the attributes for a jenkins group of nodes """

    def __init__(self, name, jenkins_query=None):
        """

        :param name:
        :param jenkins_query:
        """
        JenkinsConfig.__init__(self, name, jenkins_query)
        self.full_url = '/'.join([self.jenkins_query.base_url, 'label', name])

        if not self.full_url:
            raise FileNotFoundError('Label {} cannot be found at any level!'.format(name))

        # Json entries
        self.base_api_json_url = '/'.join([self.full_url, 'api', 'json'])

    def get_nodes(self):
        """ Parametrizes the output to nodeNames from Node section """
        return self.get_description(tree='nodes[nodeName]').get('nodes')
