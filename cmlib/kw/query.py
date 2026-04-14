#!/usr/bin/python
"""
# ******************************************************************************
# *
# *   (c) 2016-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename: kw/query.py
# *
# *   Description: Holds the connectivity object against Klocwork API
# *
# ****************************************************************************
"""
import re
import os
import json
import ssl
import time
import getpass
import urllib.parse
import urllib.request

from cmlib.kw.build import Build
from cmlib.kw.issue import Issue
from cmlib.kw.key import Key
from cmlib.kw.module import Module
from cmlib.kw.report import Report
from cmlib.kw.util import misra_codes, translate_server
from cmlib.object import TelematicsObject
from cmlib.util import util
from cmlib.util.util import KLOCWORK_SERVER


def from_json(json_object):
    if 'id' in json_object and 'file' in json_object:
        # Full fingerprint:
        # 'id', 'status', 'severity', 'severityCode', 'state', 'code', 'title', 'message', 'file', 'method', 'owner', 'taxonomyName', 'dateOriginated', 'line', 'comment', 'url', 'issueIds'
        return Issue(json_object)
    if 'id' in json_object and 'name' in json_object and 'date' in json_object and 'keepit' in json_object:
        return Build(json_object)
    if 'rows' in json_object:
        return Report(json_object)
    if 'paths' in json_object:
        return Module(json_object)
    if 'id' in json_object and 'name' in json_object:
        return Key(json_object)
    return json_object


# For querying
MAX_TRIES = 4


class KlocworkQuery(TelematicsObject):
    """ Interacts with the Klocwork Server """
    def __init__(self, project, kw_server=KLOCWORK_SERVER, build=None, base=None):
        """

        @param project:
        @param kw_server:
        @param build:
        @param base:
        """
        self._project = project
        self._user = getpass.getuser()  # current OS user
        self._host, self._port = translate_server(kw_server)
        self._kw_api = "https://{0}:{1}/review/api".format(self._host, self._port)
        self._ltoken = self.get_token()

        # Overcome SSL: CERTIFICATE_VERIFY_FAILED
        if os.name == 'posix':
            ssl._create_default_https_context = ssl._create_unverified_context
        # Could it be not related to 'nt' but python version?

        # In chase the configured project is listed as one of the supported in the server
        if project in [project.id for project in self.get_projects()]:
            if build:
                if 'jenkins' in build.lower():
                    release_base, _, build_number = build.split('_')
                    # Get the last token after splitting with an hyphen
                    # eg. otp-mdm9x28-2.y -->  otp-mdm9x28
                    release = re.search('(.*)\-(.+)', release_base).group(1)
                    base = base.split('-')[-1] if base else None
                    build_tag = "{release}-{base}-INTER{build_number}"
                    self._build = build_tag.format(release=release, base=base, build_number=build_number)
                else:
                    # this happens because the usage is distinct between KR report [release] and RN
                    # I guess distinction should be handled before ...
                    build_tag = "{build}" if 'otp' in build.lower() else "otp-{build}"
                    build = build.split('_')[0] if '_rel_' in build.lower() else build
                    self._build = build_tag.format(build=build)
            else:
                # calculate the latest build
                self._build = sorted(self.get_builds(), key=lambda b: b.date)[-1].name

            self._build = self._build.upper()
        else:
            self._build = build

        misra_code_srt = ",".join("'{}'".format(_) for _ in misra_codes)

        self.project_queries = {}
        self.project_queries.update({'C & C++': dict(title='C & C++', query="taxonomy:+'C and C++' severity:Critical,Severe,Error status:+Analyze,+Fix,+Defer build:{}".format(self._build))})
        self.project_queries.update({'Misra mandatory': dict(title='Misra mandatory', query="Code:{} status:+Analyze,Fix,Defer build:{}".format(misra_code_srt, self._build))})

    def get_token(self):
        """ Parses the information located at ltoken matching with the site being queried

        @return:
        """
        # Windows sets home to H:\ instead of C:\Users depending on the network
        home = r"C:\Users\{0}".format(self._user) if os.name == 'nt' else os.path.expanduser("~")

        ltoken_path = os.path.join(home, r".klocwork/ltoken")
        ltoken_path = os.path.normpath(ltoken_path)

        if not os.path.exists(ltoken_path):
            raise FileNotFoundError('Credentials file not found')

        with open(ltoken_path, 'r') as ltoken_file:
            lines = ltoken_file.read()
            for line in lines.splitlines():
                # Skip newlines
                if not line:
                    continue

                host, port, user, ltoken = line.strip().split(';')
                # self._user contains the Full Name of the person along with its UID
                if host == self._host and port == str(self._port) and self._user in user:
                    return ltoken

        raise TokenNotFoundError()

    def get_projects(self):
        values = dict(project=self._project, user=self._user, ltoken=self._ltoken, action="projects")
        return self._send_post(values)

    def current_modules(self):
        values = dict(project=self._project, user=self._user, ltoken=self._ltoken, action="modules")
        return self._send_post(values)

    def search(self, query=None):
        values = dict(project=self._project, user=self._user, ltoken=self._ltoken, action="search")
        if query is not None:
            values['query'] = query
        return self._send_post(values)

    def get_builds(self):
        values = dict(project=self._project, user=self._user, ltoken=self._ltoken, action="builds")
        return self._send_post(values)

    def update_build(self, build_name, new_name=None, keepit=False):
        keepit = 'true' if keepit else 'false'
        values = dict(project=self._project, name=build_name, new_name=new_name, keepit=keepit, user=self._user, ltoken=self._ltoken, action="update_build")
        return self._send_post(values)

    def report(self, x="State", y="Severity", xDrilldown=-1, yDrilldown=-1, filterQuery=None, view=None) -> list:
        """Generates a single string containing the report requested.

        Keyword arguments:
        x-axis -- options are: Module, Category, Severity, State, Status, Owner
        y-axis -- options are: Module, Category, Severity, State, Status, Owner
        filterQuery -- options are: State, Status, Severity, Module and Category
        """
        values = dict(project=self._project, user=self._user, ltoken=self._ltoken, action="report")

        if x is not None:
            values['x'] = x
        if y is not None:
            values['y'] = y
        if xDrilldown != -1:
            values["xDrilldown"] = xDrilldown
        if yDrilldown != -1:
            values["yDrilldown"] = yDrilldown
        if filterQuery is not None:
            values['filterQuery'] = filterQuery
        if view is not None:
            values['view'] = view

        # TODO: this shouldn't be returning a list
        return self._send_post(values)

    def _send_post(self, values):
        return_value = []
        data = urllib.parse.urlencode(values)
        binary_data = data.encode('utf8')

        opts = "-k" if urllib.parse.urlparse(self._kw_api).scheme == "https" else ""
        print('curl {opts} --data "{data}" {api}'.format(api=self._kw_api, data=data, opts=opts))

        # Proxy causes KW queries to fail
        util.remove_proxy(self._host)
        request = urllib.request.Request(self._kw_api, binary_data)

        for _ in range(1):
            for attempt in range(MAX_TRIES):
                try:
                    response = urllib.request.urlopen(request)
                except BaseException as e:
                    print('Retry {} after an {}'.format(attempt, e))
                    time.sleep(2)
                    last_exception = e
                else:
                    break   # Normal flow to not enter last else
            else:
                print('curl {opts} --data "{data}" {api}'.format(api=self._kw_api, data=data, opts=opts))
                print("Error: {}. Check your queries.".format(last_exception))
                for d in data.split('&'):
                    print(d)
                raise last_exception

        for record in response:
            # yield
            return_value.append(json.loads(record.decode(), object_hook=from_json))

        return return_value

    def get_project_id(self):
        for project in self.get_projects():
            if project.name == self._project:
                print("INFO: Using project_id {}".format(project.id))
                return project.id
        return ""

    def get_query(self, category, only_open=False, all_issues=False):
        """

        :param only_open:
        :return:
        """
        if all_issues:
            return self.get_all_query(self.project_queries[category])
        elif only_open:
            return self.get_open_query(self.project_queries[category])
        else:
            return self.get_new_open_fixed_queries(self.project_queries[category])

    @staticmethod
    def get_open_query(kpi_query: dict) -> list:
        """

        :param kpi_query:
        :return: list
        """
        queries = list()
        queries.append(kpi_query['title'])  # title , daah
        queries.append(kpi_query['query'] + " state:+Existing,+New")  # Open
        return queries

    @staticmethod
    def get_new_open_fixed_queries(kpi_query: dict) -> list:
        """

        :param kpi_query:
        :return: list
        """
        queries = list()
        queries.append(kpi_query['title'])
        queries.append(kpi_query['query'] + " state:+New")            # New
        queries.append(kpi_query['query'] + " state:+Existing,+New")  # Open
        queries.append(kpi_query['query'] + " state:+Fixed")          # Fixed
        return queries

    @staticmethod
    def get_all_query(kpi_query):
        """ Attaches the properties for state to the initial one based on a category

        @param kpi_query:
        @return:
        """
        queries = list()
        queries.append(kpi_query['title'])
        queries.append(kpi_query['query'] + " state:+Existing,+New,+Fixed")  # Open
        return queries


class TokenNotFoundError(Exception):
    """ Exception sent when the credentials for the specified server are not set """
