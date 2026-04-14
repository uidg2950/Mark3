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
# *   Filename: gerrit/command.py
# *
# *****************************************************************************
"""
import base64
import getpass
import json
import os
import time
import ssl
import urllib
import urllib.request
import http.client
from datetime import datetime, timedelta
from http import HTTPStatus
from http.client import NOT_FOUND
from os.path import expanduser

from cmlib.gerrit import util
from cmlib.gerrit.review import ReviewInputEncoder, ReviewerInput, HashtagsInput
from cmlib.gerrit.review import DeleteVoteInput, TopicInput
from cmlib.gerrit.util import from_json
from cmlib.util import util as cmutil
from cmlib.util.util import COMMIT_MSG_PATH

MAX_RETRIES = 3  # After 4 attempts we get a Connection Reset by Gerrit
SLEEP_TIME_SECONDS = 5


class GerritCommand:
    """ Handles the HTTP REST queries """

    def __init__(self):
        """

        """
        # NOTE: util.gerrit_host is not used because we need to match the
        # .ssh/config file in order to get the port number

        self.gerrit_host = cmutil.gerrit_host
        self.gerrit_port = 29418
        self.gerrit_url = cmutil.gerrit_url

        # Get username and password
        self.user = getpass.getuser()
        self.home_dir = r'C:\Users\{0}'.format(self.user) if os.name == 'nt' else expanduser('~')

        # Authentication
        gtoken_path = os.path.join(self.home_dir, '.gerrit', 'gtoken')
        self.gtoken_path = os.path.normpath(gtoken_path)

        self._userid, self._gtoken = self.get_token()

        # Querier Objects
        self.opener = None
        password_mgr = urllib.request.HTTPPasswordMgrWithDefaultRealm()
        password_mgr.add_password(None, self.gerrit_url, self._userid, self._gtoken)
        self.handler = urllib.request.HTTPBasicAuthHandler(password_mgr)

        # Overcome SSL: CERTIFICATE_VERIFY_FAILED
        if os.name == 'posix':
            ssl._create_default_https_context = ssl._create_unverified_context
        # Could it be not related to 'nt' but python version?
        # SSL certificate has expired and is failing on windows CI builds
        #Temporarily added this exception
        elif os.name == 'nt':
            ssl._create_default_https_context = ssl._create_unverified_context

        self.max_retries = MAX_RETRIES
        self.sleep_time_seconds = SLEEP_TIME_SECONDS

    def __enter__(self):
        """

        :return:
        """
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """

        :param exc_type:
        :param exc_val:
        :param exc_tb:
        :return:
        """
        return self

    def get_token(self):
        """ Based on a default location get the token value to communicate with the REST

        :return: tuple for user + token
        """
        gtoken_path = self.gtoken_path

        if not os.path.exists(gtoken_path):
            raise FileNotFoundError("Unable to locate: " + gtoken_path)

        # Continue with the validation
        with open(gtoken_path, 'r') as ltoken_file:
            for line in ltoken_file.readlines():

                try:
                    host, port, user, token = line.strip().split(';')
                except ValueError as value_error:
                    print("Unable to unpack: '{}'".format(line))
                    raise value_error

                if host == self.gerrit_host and int(port) == self.gerrit_port and user == self.user:
                    return user, token

            # If there we no matches raise an error
            raise TokenNotFound("No configuration found for server " + self.gerrit_host)

    def _send_get(self, url, hook=from_json, method='GET'):
        """

        :param url:
        :param hook:
        :return:
        """
        return_value = None
        last_exception = None  # Flow control flag

        # create "opener" (OpenerDirector instance)
        if not self.opener:
            self.install_opener()

        # use the opener to fetch a URL
        cmutil.debug('[{method}] {url}'.format(method=method, url=url))

        for attempt in range(self.max_retries):
            try:
                response = self.opener.open(url)
                # This is a correct execution, exit the loop
                break
            except urllib.error.HTTPError as http_error:
                last_exception = http_error
                if http_error.code == NOT_FOUND:
                    # There's nothing to be done,
                    # If we keep asking the same url we'll be kicked out of the connection.
                    print("Cannot reach {}, reason: {}".format(url, http_error.msg))
                    break
                print('Retry {} after an {}'.format(attempt, http_error), flush=True)
                time.sleep(self.sleep_time_seconds)
            except urllib.error.URLError as url_error:
                print('Retry {} after an {}'.format(attempt, url_error), flush=True)
                time.sleep(self.sleep_time_seconds)
                last_exception = url_error
            except http.client.RemoteDisconnected as remote_disconnected:
                print('Retry {} after an {}'.format(attempt, remote_disconnected), flush=True)
                time.sleep(self.sleep_time_seconds * 2)
                last_exception = remote_disconnected

        if last_exception:
            raise last_exception

        content_type = response.headers['Content-Type']
        response_bytes = response.read()

        if 'application/json' in content_type:
            response_string = response_bytes.decode('UTF-8', 'ignore')

            # To prevent against Cross Site Script Inclusion (XSSI) attacks,
            # the JSON response body starts with a magic prefix line that must
            # be stripped before feeding the rest of the response body to a JSON:
            response_string = '\n'.join(response_string.splitlines()[1:])
            return_value = json.loads(response_string, object_hook=hook)

        elif 'text/plain' in content_type:

            # The content is returned as base64 encoded string.
            # The HTTP response Content-Type is always text/plain, reflecting
            # the base64 wrapping.
            # A Gerrit-specific X-FYI-Content-Type header is returned
            # describing the server detected content type of the file.

            response_string = base64.b64decode(response_bytes).decode("utf-8", 'ignore')
            return_value = {'content': response_string,
                            'content_type': response.headers.get('X-FYI-Content-Type')}

        return return_value

    def _send_post(self, url, values, hook=from_json, method="POST"):
        """ Sends a POST request and handles its response

        @param url: api entry
        @param values: encoded values sent as payload
        @param hook: routing to parse the json response into Objects
        @return:
        """
        return_value = []
        last_exception = None  # Flow control flag
        data = json.dumps(values.__dict__, cls=ReviewInputEncoder).encode('utf8')

        # Install the opener for each query. We cannot guarantee the url calls won't be polluted
        # by another inner calls.
        self.install_opener()

        cmutil.debug('[{method}] {url}'.format(method=method, url=url))
        headers = {'Content-Type': 'application/json; charset=UTF-8', 'Connection': 'keep-alive'}
        request = urllib.request.Request(url, data, headers, method=method)

        for _ in range(1):
            for attempt in range(self.max_retries):
                try:
                    with urllib.request.urlopen(request, timeout=30) as response:
                        response_bytes = response.read()
                        response_string = response_bytes.decode('UTF-8', 'ignore')
                        response_string = '\n'.join(response_string.splitlines()[1:])

                        # If theres nothing to parse do no even try it
                        if response.code != http.client.NO_CONTENT:  # 200
                            return_value = json.loads(response_string, object_hook=hook)

                except urllib.error.HTTPError as http_error:

                    # In case of UNPROCESSABLE_ENTITY or CONFLICT there's really nothing we can do
                    # but inform and let it pass with a null result
                    if http_error.code in [HTTPStatus.UNPROCESSABLE_ENTITY, HTTPStatus.CONFLICT]:
                        print('[Warning] Skipping based on', http_error)
                        break

                    # In case of internal or authentication error we might have a chance to recover
                    if http_error.code in [HTTPStatus.INTERNAL_SERVER_ERROR, HTTPStatus.FORBIDDEN]:
                        print('Retry {} after an {}'.format(attempt, http_error), flush=True)
                        time.sleep(self.sleep_time_seconds)
                        last_exception = http_error
                        continue

                    if http_error.code in [HTTPStatus.BAD_REQUEST]:
                        print('Error [{}] {}'.format(http_error.code, http_error.reason))
                        break

                    # In case of UNAUTHORIZED there's really nothing we can do
                    # but inform and let it pass with a null result
                    if http_error.code in [HTTPStatus.UNAUTHORIZED]:
                        print('Error [{}] {}'.format(http_error.code, http_error.reason))
                        print('Data: {}'.format(data))
                        break

                    # Not handled exception, implement according to the severity of the error
                    raise last_exception

                except BaseException as base_exception:
                    print('[Gerrit] Retry {} after an {}.. going to sleep for {}s'
                          .format(attempt, base_exception, self.sleep_time_seconds))
                    time.sleep(self.sleep_time_seconds)
                    last_exception = base_exception
                else:
                    break  # Regular flow to avoid the last else execution
            else:
                raise last_exception

        return return_value

    # Projects endpoint
    def query_changes(self, change_id=None, commit_id=None, flags=[], query=None,
                      amp_flags=None, params=[], quote=True):
        """

        :param change_id:
        :param commit_id:
        :param flags:
        :param query:
        :param amp_flags:
        :param params:
        :param quote: If True, the special characters in query are
                            replaced using the %xx escape. Also spaces are
                            replaced by plus signs. Plus signs in original
                            query are escaped as well.
        :return: As result a list of ChangeInfo entries is returned. The
        change output is sorted by the last update time, most recently
        updated to oldest updated
        """
        # TODO: support open queries
        if change_id:
            parsed_change_id = util.parse_change_id(change_id)
            query = '?q={type}:{id}{flags}'.format(type='change', id=parsed_change_id,
                                                   flags='{flags}')
        elif commit_id:
            parsed_change_id = commit_id
            query = '?q={type}:{id}{flags}'.format(type='commit', id=parsed_change_id,
                                                   flags='{flags}')
        elif query:
            if quote:
                query = urllib.parse.quote_plus(query)
            query = '?q={query}{flags}'.format(query=query, flags='{flags}')
        else:
            # default
            parsed_change_id = '123'
            query = '?q={type}:{id}{flags}'.format(type='change', id=parsed_change_id,
                                                   flags='{flags}')

        if flags:
            flag_str = '&'.join('o={}'.format(flag) for flag in flags)
            flag_str = '&' + flag_str if flag_str else flag_str
        else:
            flag_str = ''

        if amp_flags:
            amp_flags_str = '&'.join(flag for flag in amp_flags)
            flag_str = flag_str + '&' + amp_flags_str if amp_flags_str else flag_str

        if params:
            params_str = '+'.join(param for param in params)
            flag_str = '+' + params_str + flag_str

        query = query.format(flags=flag_str)
        url = '/'.join([self.gerrit_url, 'a', 'changes', query])

        return self._send_get(url)

    def get_change(self, change_id, package=None, branch=None, detail=False):
        """ Based on a ChangeId retrieve the basic details for a review

        :param package:
        :param branch:
        :param change_id:
        :param detail: Retrieves labels, detailed labels, detailed accounts, reviewer updates,
                       and messages as well.
        :return:
        """

        parsed_change_id = util.parse_change_id(change_id, package, branch)
        url = '/'.join([self.gerrit_url, 'a', 'changes', parsed_change_id])

        if detail:
            url = '/'.join([url, 'detail'])

        return self._send_get(url)

    def get_merged_changes_since(self, days=1, flags=[]):
        """

        :param days:
        :param flags:
        :return:
        """
        since = datetime.now() - timedelta(days=days)
        since = since.strftime('%Y-%m-%d')
        flag_str = '&'.join('o={}'.format(flag) for flag in flags)
        flag_str = '&' + flag_str if flag_str else flag_str
        query = '?q=status:merged+after:' + since + flag_str
        url = '/'.join([self.gerrit_url, 'a', 'changes', query])
        return self._send_get(url)

    def get_commit(self, change_id, package=None, branch=None, revision_id=None):
        """

        :param change_id:
        :param package:
        :param branch:
        :param revision_id:
        :return:
        """
        if not revision_id:
            revision_id = 'current'
        parsed_change_id = util.parse_change_id(change_id, package, branch)
        url = '/'.join([self.gerrit_url, 'a', 'changes', parsed_change_id, 'revisions',
                        revision_id, 'commit'])

        return self._send_get(url)

    def get_content(self, change_id, file_id, package=None, branch=None, revision_id='current'):
        """Queries against the server using the REST API
        '/changes/{change-id}/revisions/{revision-id}/files/{file-id}/content'
        :return:
        """
        parsed_file_id = util.parsed_file_id(file_id)
        parsed_change_id = util.parse_change_id(change_id, package, branch)
        url = '/'.join(['a', 'changes', parsed_change_id,
                        'revisions', revision_id,
                        'files', parsed_file_id,
                        'content'])
        url = urllib.parse.urljoin(self.gerrit_url, url)

        return self._send_get(url)

    def get_related_changes(self, change_id, package=None, branch=None, revision_id='current'):
        """

        :param change_id:
        :param package:
        :param branch:
        :param revision_id:
        :return:
        """
        parsed_change_id = util.parse_change_id(change_id, package, branch)
        url = '/'.join([self.gerrit_url, 'a', 'changes', parsed_change_id, 'revisions',
                        revision_id, 'related'])

        return self._send_get(url)

    def list_files(self, change_id, package=None, branch=None, revision_id='current'):
        """

        :param change_id:
        :param package:
        :param branch:
        :param revision_id:
        :return:
        """

        parsed_change_id = util.parse_change_id(change_id, package, branch)
        url = '/'.join(['a', 'changes', parsed_change_id, 'revisions', revision_id, 'files'])
        url = urllib.parse.urljoin(self.gerrit_url, url)

        return self._send_get(url)

    def get_modified_files(self, change_id, package=None, branch=None, revision_id='current'):
        """ Queries for list_files and processes the output based on a criteria

            Removes COMMIT_MSG
            Removes the deleted files
        """

        changed_files = self.list_files(change_id, package, branch, revision_id)

        # Filter for changes with size associated
        changed_files = [k for k, v in changed_files.items() if v['size']]

        # Remove COMMIT_MSG_PATH
        changed_files = [f for f in changed_files if f != COMMIT_MSG_PATH]

        return changed_files

    def set_review(self, change_id, package=None, branch=None, revision_id='current',
                   review_input=None):
        """Sets a review on a revision

        The review must be provided in the request body as a ReviewInput entity

        @param change_id:
        @param package:
        @param branch:
        @param revision_id:
        @param review_input: ReviewInput instance
        @return: ReviewResult
        """

        if not review_input:
            raise Exception('A Review must be provided')

        parsed_change_id = util.parse_change_id(change_id, package, branch)
        url = '/'.join(['a', 'changes', parsed_change_id, 'revisions', revision_id, 'review'])
        url = urllib.parse.urljoin(self.gerrit_url, url)

        return self._send_post(url, review_input)

    def add_reviewer(self, change_id, package=None, branch=None, account_entry=None):
        """Sets a review on a revision

        The review must be provided in the request body as a ReviewInput entity


        @param change_id: Unique identifier string valid in the context of a package
        @param package: Repository name
        @param branch: Repository branch
        @param account_entry: AccountInfo instance

        :return: ReviewerResult object
        """
        return_value = None
        if not hasattr(account_entry, 'email'):
            print("INFO: No email defined on adding reviewer.")
            return return_value

        reviewer_input = ReviewerInput({'reviewer': account_entry.account_id})
        parsed_change_id = util.parse_change_id(change_id, package, branch)
        url = '/'.join(['a', 'changes', parsed_change_id, 'reviewers'])
        url = urllib.parse.urljoin(self.gerrit_url, url)

        try:
            return_value = self._send_post(url, reviewer_input)
        except http.client.RemoteDisconnected as remote_disconnected:
            print('Unable to add {} as reviewer. INFO:{}'.format(account_entry.email,
                                                                 remote_disconnected))

        return return_value

    def list_reviewers(self, change_id, package=None, branch=None):
        """Lists the reviewers of a change (review)

        :param change_id:
        :param package:
        :param branch:
        :return:
        """
        parsed_change_id = util.parse_change_id(change_id, package, branch)
        url = '/'.join(['a', 'changes', parsed_change_id, 'reviewers'])
        url = urllib.parse.urljoin(self.gerrit_url, url)

        return self._send_get(url)

    def list_votes(self, change_id, account_id):
        """ Lists the votes for a specific reviewer of the change.

        GET /changes/{change-id}/reviewers/{account-id}/votes

        @param change_id: Unique identifier string valid in the context of a package
        @param account_id: Identifier that uniquely identifies one account.

        :return: HTTP/1.1 204 No Content
        """
        return_value = dict()

        account_id = str(account_id)
        change_id = util.parse_change_id(change_id)
        url = '/'.join(['a', 'changes', change_id, 'reviewers', account_id, 'votes/'])
        url = urllib.parse.urljoin(self.gerrit_url, url)

        try:
            return_value = self._send_get(url)
        except urllib.error.HTTPError as http_error:
            if http_error.code == NOT_FOUND:
                print('No votes could be found for: ' + url)
            else:
                raise http_error

        return return_value

    def delete_vote(self, change_id, account_id, label_id):
        """ Deletes a single vote from a change

        POST /changes/{change-id}/reviewers/{account-id}/votes/{label-id}/delete

        @param change_id: Unique identifier string valid in the context of a package
        @param account_id: Identifier that uniquely identifies one account.
        @param label_id: Code-Review|Verified

        :return: HTTP/1.1 204 No Content
        """
        change_id = util.parse_change_id(change_id)
        account_id = str(account_id)
        delete_vote_input = DeleteVoteInput()
        url = '/'.join(['a', 'changes', change_id, 'reviewers', account_id, 'votes',
                        label_id, 'delete'])
        url = urllib.parse.urljoin(self.gerrit_url, url)

        return self._send_post(url, delete_vote_input)

    def get_topic(self, change_id, package, branch):
        """ Retrieves the topic of a change

        GET /changes/{change-id}/topic HTTP/1.0

        @param change_id: Unique identifier string valid in the context of a package
        @param package: Repository name
        @param branch: Repository branch
        """
        parsed_change_id = util.parse_change_id(change_id, package, branch)
        url = '/'.join(['a', 'changes', parsed_change_id, 'topic'])
        url = urllib.parse.urljoin(self.gerrit_url, url)
        return self._send_get(url)

    def set_topic(self, change_id, package, branch, topic: str):
        """Sets the topic of a change.

        PUT /changes/{change-id}/topic HTTP/1.0

        @param change_id: Unique identifier string valid in the context of a package
        @param package: Repository name
        @param branch: Repository branch
        @param topic: Sting value to be set in the field
        @return: As response the new topic is returned.
        """
        parsed_change_id = util.parse_change_id(change_id, package, branch)
        url = '/'.join(['a', 'changes', parsed_change_id, 'topic'])
        url = urllib.parse.urljoin(self.gerrit_url, url)

        # Forge the topic as data encoded
        topic_input = TopicInput(dict(topic=topic))

        return self._send_post(url, topic_input, method="PUT")

    def get_hashtags(self, change_id, package, branch) -> list:
        """ Gets the hashtags associated with a change

        GET /changes/{change-id}/hashtags HTTP/1.0


        @param change_id: Unique identifier string valid in the context of a package
        @param package: Repository name
        @param branch: Repository branch
        """
        parsed_change_id = util.parse_change_id(change_id, package, branch)
        url = '/'.join(['a', 'changes', parsed_change_id, 'hashtags'])
        url = urllib.parse.urljoin(self.gerrit_url, url)

        return self._send_get(url)

    def set_hashtags(self, change_id, package, branch, hashtags: dict):
        """ Sets the topic hashtags.

        POST /changes/{change-id}/hashtags HTTP/1.0

        @param change_id: Unique identifier string valid in the context of a package
        @param package: Repository name
        @param branch: Repository branch
        @param hashtags: Dictionary matching the HashtagsInput

        @return: As response the change’s hashtags are returned as a list of strings.
        """
        parsed_change_id = util.parse_change_id(change_id, package, branch)
        url = '/'.join(['a', 'changes', parsed_change_id, 'hashtags'])
        url = urllib.parse.urljoin(self.gerrit_url, url)

        # Forge the topic as data encoded
        hashtag_input = HashtagsInput(hashtags)

        return self._send_post(url, hashtag_input)

    # Projects endpoint
    def get_branch(self, project_name, branch_id):
        """

        :param project_name:
        :param branch_id:
        :return:
        """
        parsed_project_name = urllib.parse.quote_plus(project_name)
        url = '/'.join([self.gerrit_url, 'a', 'projects', parsed_project_name, 'branches',
                        branch_id])
        return self._send_get(url)

    def get_description(self, project_name):
        """

        :param project_name:
        :return:
        """
        parsed_project_name = urllib.parse.quote_plus(project_name)
        url = '/'.join([self.gerrit_url, 'a', 'projects', parsed_project_name, 'description'])
        return self._send_get(url)

    def list_projects(self, substring=None, prefix=None, regex=None):
        """

        :param substring:
        :param prefix:
        :param regex:
        :return:
        """
        url = '/'.join([self.gerrit_url, 'a', 'projects'])

        if prefix:
            prefix = urllib.parse.quote_plus(prefix)
            url += '/?p={}'.format(prefix)
        elif regex:
            regex = urllib.parse.quote_plus(regex)
            regex = r'p1%2F.*{}'.format(regex)
            url += '/?r={}'.format(regex)
        elif substring:
            url += '/?m={}'.format(substring)

        return self._send_get(url)

    # List Tags
    def list_tags(self, project_name):
        """ List the tags of a project.

        GET /projects/{project-name}/tags HTTP/1.0

        :param project_name:
        :return: Tags in project
        """
        parsed_project_name = urllib.parse.quote_plus(project_name)
        url = '/'.join([self.gerrit_url, 'a', 'projects', '{}/tags'.format(parsed_project_name)])
        return self._send_get(url, None)

    # Access
    def get_access_rights(self, project_name):
        """

        :param project_name:
        :return:
        """
        parsed_project_name = urllib.parse.quote_plus(project_name)
        project_parameter = '?project={}'.format(parsed_project_name)
        url = '/'.join([self.gerrit_url, 'a', 'access', project_parameter])
        # Since accessing the project access rules can be applied on several projects at a time
        # We limit the results to one by calling the dic entry directly.
        return self._send_get(url).get(project_name, None)

    # Group endpoint
    def get_group(self, uuid):
        """

        :param uuid:
        :return:
        """
        group_id = uuid
        url = '/'.join([self.gerrit_url, 'a', 'groups', group_id])
        return self._send_get(url)

    def get_group_members(self, uuid):
        """

        :param uuid:
        :return:
        """
        group_id = uuid
        url = '/'.join([self.gerrit_url, 'a', 'groups', group_id, 'members'])
        return self._send_get(url)

    # Accounts endpoint
    def get_account(self, account_id, detail=False):
        """

        :param account_id:
        :param detail: Retrieves the details of an account as an AccountDetailInfo entity.

        :return:
        """
        account_id = str(account_id)
        url = '/'.join([self.gerrit_url, 'a', 'accounts', account_id, 'detail' if detail else ''])
        return self._send_get(url)

    def get_self_account_info(self):
        """ Get self account id

        @return: AccountInfo entity
        """
        url = '/'.join([self.gerrit_url, 'a', 'accounts', 'self'])
        return self._send_get(url)

    def install_opener(self):
        """ Add opener context to the URLs """
        self.opener = urllib.request.build_opener(self.handler)

        # Install the opener.
        # Now all calls to urllib.request.urlopen use our opener.
        urllib.request.install_opener(self.opener)


class TokenNotFound(FileNotFoundError):
    """ Exception for not authentication token related to the server """
