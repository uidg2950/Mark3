#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2016 - 2025 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename: query.py
# *
# * Description: Library to handle jenkins operations
# *
# *****************************************************************************
"""
import base64
import copy
import getpass
import http
import json
import os
import ssl
import time
import urllib
import urllib.request
import shutil

from urllib import error
from urllib.parse import urljoin

from cmlib.util import util
from cmlib.util import sanitize

FOLDER_CLASS = 'com.cloudbees.hudson.plugins.folder.Folder'
try:
    docdir = os.environ['DOCDIR']
except KeyError:
    raise BaseException("ERROR: environment not set")


def filter_job_name(job):
    if job['_class'] != FOLDER_CLASS:
        return job
    return


def is_folder(item):
    """ Whether  or not qualifies to be a folder

    @param item: Dictionary for a Jenkins items
    @return: Boolean
    """
    return item['_class'] == FOLDER_CLASS and item['name'] != 'Z_Disabled'


class JenkinsAPI:
    """ Handles the connectivity against a Jenkins Server """

    def __init__(self, jenkins_host=None, jenkins_port=None, initialize=True, job_base_name=None):
        """

        """
        self.user = getpass.getuser()
        try:
            self.domain = os.environ['USERDOMAIN']
        except KeyError:
            self.domain = 'AUTOMOTIVE-WAN'
        self.home_dir = r'C:\Users\{0}'.format(self.user) if os.name == 'nt' else os.path.expanduser('~')
        http_ports = [8080, 80, 9081]
        self.jenkins_host = jenkins_host if jenkins_host else util.jenkins_host
        self.jenkins_port = jenkins_port if jenkins_port else util.jenkins_port
        # Future integrator, port needs to be included for jenkins requests
        prefix = 'https' if self.jenkins_port not in http_ports else 'http'
        self.base_url = '{prefix}://{host}:{port}'.format(
            prefix=prefix,
            host=self.jenkins_host,
            port=self.jenkins_port
        )
        self.crumb_url = urljoin(
            self.base_url,
            'crumbIssuer/api/xml?xpath=concat(//crumbRequestField,":",//crumb)'
        )
        self.base_api_url = urljoin(self.base_url, 'api')
        self.base_api_json_url = urljoin(self.base_api_url, 'api/json')

        self._userid, self._jtoken = self.get_token()
        self.base_curl_url = '{prefix}://{user}:{token}@{host}:{port}'.format(\
            prefix=prefix, \
            host=self.jenkins_host,\
            port=self.jenkins_port, \
            user=self._userid, \
            token=self._jtoken)
        format_scrumb = 'crumbIssuer/api/xml?xpath=concat(//crumbRequestField,\\":\\",//crumb)'
        self.curl_crumb_url = urljoin(self.base_curl_url, format_scrumb)

        # Queries Objects
        self.opener = None
        self.crumb = None

        # Overcome SSL: CERTIFICATE_VERIFY_FAILED
        if os.name == 'posix':
            ssl._create_default_https_context = ssl._create_unverified_context

        auth_header = ':'.join([self._userid, self._jtoken])
        auth_header = base64.b64encode(auth_header.encode('utf-8'))
        self.headers = [('Authorization', 'Basic ' + auth_header.decode())]

        # Proxy causes KW queries to fail
        util.remove_proxy(self.jenkins_host)

        self.max_retries = 8
        self.sleep_time_seconds = 10

        # Initialization
        if self.jenkins_port not in http_ports:
            self.crumb = tuple(self.get_crumb().split(':'))
            self.headers.append(self.crumb)

        # Save already queried folders and jobs
        self.job_base_name = job_base_name
        self.job_map = dict()  # Container to store jobs found by mapping with Jenkins API
        self.job_map_from_json = dict()  # Container to store jobs found on json file cache
        self.json_job_finder_cache = 'jenkins_job_finder_cache.json'
        self.json_job_finder_local = os.path.join(os.getcwd(), self.json_job_finder_cache)
        self.json_job_finder_remote = os.path.join(docdir, 'cache', self.json_job_finder_cache)

        # Only initialize if you require the jobs to be loaded
        if initialize:
            if self.job_base_name:
                # If there's a targeted job try to locate it in the cache
                self.load_json_cache()
                if not self.search_job_from_json():
                    # If the job is not found in the cache trigger a refresh
                    self.map_all_jobs(refresh_cache=True)
            else:
                # Not targeted job instances will refresh everything by default
                self.map_all_jobs()

    def get_token(self):
        """

        :rtype : str
        """
        ltokenpath = os.path.join(self.home_dir, r".jenkins/jtoken")
        ltokenpath = os.path.normpath(ltokenpath)

        try:
            with open(ltokenpath, 'r') as ltokenfile:
                for r in ltokenfile:
                    host, port, userid, token = r.strip().split(';')
                    if host == self.jenkins_host and port == str(self.jenkins_port) and userid == self.user:
                        return userid, token
                else:
                    raise BaseException('No jenkins server available')

        except FileNotFoundError:
            error_msg = '{} not found'.format(ltokenpath)
            raise BaseException(error_msg)

    def get_crumb(self):
        """
        :return:
        """
        return self._send_post(url=self.crumb_url)

    def _send_post(self, values=None, url=None, plain_text=True, **kwargs):
        """
        :param values:
        :param url:
        :method str:
        :return:
        """
        response_string = ''

        if values:
            data = urllib.parse.urlencode(values)
            binary_data = data.encode('utf-8')
        else:
            binary_data = None

        url = self.base_url if not url else url

        if not self.opener:
            self.opener = urllib.request.build_opener()
            self.opener.addheaders = self.headers
            urllib.request.install_opener(self.opener)

        print('DEBUG: POST {}'.format(url))
        for _ in range(1):
            for attempt in range(self.max_retries):
                try:
                    request = urllib.request.Request(url, binary_data, **kwargs)
                    response = urllib.request.urlopen(request)
                    response_bytes = response.read()
                    response_string = response_bytes.decode('UTF-8', 'ignore') if plain_text else response_bytes
                except urllib.error.HTTPError as e:
                    if e.code == 404:
                        util.debug('Attempt {} after an {}'.format(attempt + 1, e))
                        break
                    util.debug('Retry {} after an {}'.format(attempt + 1, e))
                    time.sleep(self.sleep_time_seconds)
                    last_exception = e
                except urllib.error.URLError as e:
                    util.debug('Retry {} after an {}'.format(attempt + 1, e))
                    time.sleep(self.sleep_time_seconds)
                    last_exception = e
                except http.client.IncompleteRead as e:
                    util.debug('Retry {} after an {}'.format(attempt + 1, e))
                    time.sleep(self.sleep_time_seconds)
                    last_exception = e
                else:
                    break  # Normal flow to not enter last else
            else:
                raise last_exception

        return response_string

    def _send_get(self, url, values):
        '''

        :param url:
        :return:
        '''
        return_value = None

        data = urllib.parse.urlencode(values)

        url = '&'.join([url, data])
        # create "opener" (OpenerDirector instance)
        if not self.opener:
            self.opener = urllib.request.build_opener()
            self.opener.addheaders = self.headers
            # Now all calls to urllib.request.urlopen use our opener.
            urllib.request.install_opener(self.opener)

        # use the opener to fetch a URL
        print('DEBUG: GET {}'.format(url))

        try:
            response = self.opener.open(url)
            return_value = response.read()
        except error.HTTPError:
            print('Error: Unable to fetch {}'.format(url))

        return return_value

    def _send_curl(self, filename, url):
        '''

        :param filename:
        :param url:
        :return:
        '''
        local_file = 'modifiedlocalconfig.xml'

        with open(local_file, 'w') as file:
            file.write(filename)

        # For some reason ctml doesnt like to be the proxy for this request
        proxy = 'http_proxy=' if os.name == 'posix' else ''

        # Add CRUMB, thanks to Jenkins 2.0
        # -k, --insecure:  (SSL) This option explicitly allows curl to perform
        # "insecure" SSL connections and transfer
        curl_crumb_template_cmd = """{proxy} curl -s -k "{url}" """
        curl_cmd = curl_crumb_template_cmd.format(url=self.curl_crumb_url, proxy=proxy)
        print('DEBUG: CMD {}'.format(curl_cmd))
        crumb_str = util.execute_cmd(curl_cmd, cwd=os.getcwd(), verbose=False)

        headers = '-H "{crumb}"'.format(crumb=crumb_str)
        curl_template_cmd = '{proxy} curl -k -X POST {headers} {url} --data-binary "@{file}"'
        curl_cmd = curl_template_cmd.format(url=url, headers=headers, file=local_file, proxy=proxy)
        print('DEBUG: CMD {}'.format(curl_cmd))

        return util.execute_cmd(curl_cmd, cwd=os.getcwd())

    def get_plain_file(self, url=None):
        values = dict()
        return self._send_post(values, url=url)

    def get_file(self, url=None):
        values = dict()
        return self._send_post(values, url=url, plain_text=False)

    def get_json(self, url=None, values=None):
        values = dict() if not values else values
        response = self._send_post(values=values, url=url)
        if response:
            response = json.loads(response)
        else:
            response = None

        return response

    def set_configuration(self, config_xml, url):
        return self._send_curl(filename=config_xml, url=url)

    def trigger_parametrized_job(self, job_name, values):
        """

        :param job_name:
        :param values:
        :return:
        """
        job_name = sanitize.sanitizeString(job_name)
        jenkins_job_name = self.get_job_full_url(job_name)

        if not jenkins_job_name:
            raise BaseException("Jenkins job '{}' could not be found".format(job_name))

        jenkins_job_name = jenkins_job_name[:-1] if jenkins_job_name.endswith('/') else jenkins_job_name
        token = os.path.basename(jenkins_job_name)

        token = 'buildWithParameters?token={}'.format(token)
        url = '/'.join([jenkins_job_name, token])

        return self._send_get(url, values)

    def get_job_list(self, url=None):
        values = {'tree': 'jobs[name,url,color]'}
        url = url.replace(' ', '%20') if url else self.base_api_json_url
        job_list = self._send_post(values, url)
        job_list = json.loads(job_list)['jobs']

        return job_list

    def get_job_full_url(self, job_name):
        """

        :param job_name:
        :return:
        """
        job_list = self.job_map.get(job_name, None)
        if job_list and len(job_list) > 1:
            message = 'WARNING: multiple occurrences {} for {} were found, using the last one'
            print(message.format(job_list, job_name))

        try:
            job_full_url = job_list[-1]['url']
        except (KeyError, TypeError):
            job_full_url = None

        return job_full_url

    def map_all_jobs(self, url=None, keep_mapping=True, refresh_cache=False):
        """

        @param keep_mapping:
        @param url:
        @param refresh_cache:
        @return:
        """
        url = url if url else self.base_api_json_url

        # If job base name is None it will search throughout all folders
        job_name_to_stop_mapping = self.job_base_name

        # Look in the root level
        job_list = self.get_job_list(url)
        job_name_list = list(filter(filter_job_name, job_list))

        # Add the jobs to the map
        for job in job_name_list:
            if job['name'] in self.job_map:
                # Since job['name'] is not unique we need to check one mor level in case there are
                # multiple instances for the same job. Later it's consumer responsibility to check
                # which one of the jobs is required.
                if job not in self.job_map[job['name']]:
                    self.job_map[job['name']].append(job)
            else:
                # Add the job with name as the key
                self.job_map.update({job['name']: [job]})
            if job_name_to_stop_mapping == job['name']:
                # If job base name is found it will stop mapping
                keep_mapping = False
                return keep_mapping

        jenkins_folders = [item for item in job_list if is_folder(item)]
        for folder in jenkins_folders:
            folder_api_json_url = urljoin(folder['url'], 'api/json')
            # Condition to stop recursion and propagate flag
            if keep_mapping:
                keep_mapping = self.map_all_jobs(folder_api_json_url, keep_mapping)

        if refresh_cache:
            self.update_job_finder_json()

        return keep_mapping

    def update_job_finder_json(self):
        """

        @return:
        """
        try:
            from filelock import FileLock, Timeout
        except ImportError as import_error:
            print('Unable to import:', import_error)
            return

        json_job_finder_remote = self.json_job_finder_remote
        lock_file = '{}{}'.format(json_job_finder_remote, '.lock')

        self.job_map_from_json = copy.deepcopy(self.job_map)

        try:
            # Create file lock to avoid another instance holds the file
            with FileLock(lock_file).acquire(timeout=30):
                # Update cache file
                with open(json_job_finder_remote, 'w') as json_job_finder_remote_file:
                    json.dump(self.job_map, json_job_finder_remote_file)
        except Timeout as timeout:
            print(timeout)

    def load_json_cache(self):
        """

        @return:
        """
        # Remove old cache
        if os.path.exists(self.json_job_finder_local):
            os.remove(self.json_job_finder_local)

        self.acquire_json_cache()

        try:
            # Copy cache file into local workspace
            with open(self.json_job_finder_local) as json_file:
                data = json.load(json_file)
                self.job_map = copy.deepcopy(data)
                self.job_map_from_json = copy.deepcopy(data)
        except FileNotFoundError:
            util.debug('Unable to retrieve local copy for {}'.format(self.json_job_finder_local))

        # Once loaded we don't require it anymore
        if os.path.exists(self.json_job_finder_local):
            os.remove(self.json_job_finder_local)

    def search_job_from_json(self):
        """

        @return: Either the job was found in the cache or the job is valid
        """
        found = None
        job_base_name = self.job_base_name

        if job_base_name and job_base_name in self.job_map_from_json:
            try:
                # Verify if job's URL is still valid
                url = self.job_map_from_json[self.job_base_name][-1]['url']
                found = urllib.request.urlopen(url, timeout=10)
            except (error.URLError, error.HTTPError):
                util.debug("URL '{}' is no longer available".format(job_base_name))

        return found

    def acquire_json_cache(self):
        """ Retrieves either if the json_job_finder_remote json file was copied locally """
        json_acquired = False
        json_job_finder_local = self.json_job_finder_local
        lock_file = '{}{}'.format(self.json_job_finder_remote, '.lock')

        try:
            from filelock import FileLock, Timeout

            if os.path.exists(self.json_job_finder_remote):
                # Create file lock to avoid another instance holds the file
                with FileLock(lock_file).acquire(timeout=30):
                    json_acquired = shutil.copy2(self.json_job_finder_remote, json_job_finder_local)
        except ImportError as import_error:
            print('Unable to import:', import_error)
        except Timeout as timeout:
            print(timeout)

        return json_acquired

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """ Exit function """
        urllib.request.urlcleanup()

        return self

    def __str__(self):
        """compute the "informal" string representation of an object.

        :return: str
        """
        header = '---{0}:\n'.format(self.__class__)
        string = [None if att.startswith('_') else att for att in dir(self)]
        string = sorted(filter(None, string), key=len)
        string = ['{0}: {1}'.format(att, getattr(self, att)) for att in string]

        return header + '\n'.join(string) + '\n'
