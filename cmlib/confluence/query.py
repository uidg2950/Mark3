#!/usr/bin/python
"""
# ******************************************************************************
# *
# * (c) 2013-2023 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename: confluence/query.py
# *
# * Description: Satisfies utilities to treat and transfer confluence data
# *
# ******************************************************************************
"""
import base64
import getpass
import http
import json
import os
import time
import urllib
import urllib.request
from urllib.parse import urlparse

from cmlib.confluence import CONFLUENCE_HOST, CONFLUENCE_CONTENT_API_URL, CONFLUENCE_USER_API_URL
from cmlib.confluence import ConfluenceAlreadyExistException, PageNotFoundException
from cmlib.confluence import CONFLUENCE_API_SEARCH_URL, from_json, CONFLUENCE_SPACE_DEFAULT
from cmlib.util import util
from cmlib.util.util import remove_proxy, load_properties

# Search operators
EXACT = '='
CONTAINS = '~'


def forge_cql(space, content_type=None, title=None):
    """
    :param space: mandatory Confluence page
    :param content_type: such as pages, blog posts, comments or user profiles
    :param title: contains search for title

    """
    params = dict()

    # Exact search
    # Mandatory space search

    params['space'] = EXACT + space
    if content_type:
        params['type'] = EXACT + content_type
    if title:
        params['title'] = EXACT + r'"{title}"'.format(title=title)

    query = ' and '.join('{}{}'.format(k, v) for k, v in params.items())

    # Finally make the query suitable for http
    query = urllib.parse.quote_plus(query, safe=CONTAINS+EXACT)

    return query


class Query:
    """ Confluence connector """

    def __init__(self):
        self.user = getpass.getuser()

        home = os.environ['USERPROFILE'] if os.name == 'nt' else os.path.expanduser('~')
        credentials_filename = os.path.normpath(os.path.join(home, r'.credentials/dpfil02'))
        properties = load_properties(credentials_filename)
        try:
            self.user = properties['username']
            self.password = properties['password']
        except KeyError:
            raise KeyError('Credentials file is not set: {}'.format(credentials_filename))

        # Queries Objects
        self.base_url = CONFLUENCE_CONTENT_API_URL
        self.base_user_url = CONFLUENCE_USER_API_URL
        self.base_search_url = CONFLUENCE_API_SEARCH_URL
        self.opener = None

        auth_header = ':'.join([self.user, self.password])
        auth_header = base64.b64encode(auth_header.encode('utf-8'))

        # Consumed by opener (get/post)
        self.headers_list = [
            ('Authorization', 'Basic ' + auth_header.decode()),
            ('Content-Type', 'application/json'),
            ('Accept', 'application/json'),
            ('X-Atlassian-Token', 'no-check')
        ]

        # Consumed by http (put)
        self.headers_dict = {
            'Authorization': 'Basic ' + auth_header.decode(),
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'X-Atlassian-Token': 'no-check'
        }

        self.headers_attachment_dict = {
            'Authorization': 'Basic ' + auth_header.decode(),
            'X-Atlassian-Token': 'no-check'
        }

        # Proxy causes KW queries to fail
        remove_proxy(CONFLUENCE_HOST)

    #
    #  Communication Stuff
    #
    def send_get(self, url, values={}):
        """

        :param url:
        :param values:
        :return:
        """
        if values:
            data = urllib.parse.urlencode(values)
            url = '&'.join([url, data])

        # create "opener" (OpenerDirector instance)
        if not self.opener:
            self.opener = urllib.request.build_opener()
            self.opener.addheaders = self.headers_list
            # Now all calls to urllib.request.urlopen use our opener.
            urllib.request.install_opener(self.opener)

        # use the opener to fetch a URL
        print('DEBUG: GET {}'.format(url))

        try:
            response = self.opener.open(url)
            content_type = response.headers['Content-Type']
            response_bytes = response.read()
        except http.client.IncompleteRead as incomplete_read:
            print("Response came back empty: {}".format(url))
            raise incomplete_read
        except urllib.error.HTTPError as http_error:
            phrase = http.HTTPStatus(http_error.code).phrase
            print("HTTP error [{}]".format(phrase))
            raise http_error

        response_string = response_bytes.decode('UTF-8', 'ignore')
        if 'application/json' in content_type:
            return_value = json.loads(response_string, object_hook=from_json)
        elif 'application/octet-stream;charset=UTF-8' in content_type:
            return_value = response_string
        else:
            return_value = response_string

        return return_value

    def _send_post(self, url, values=None):
        '''
        :param values:
        :param url:
        :return:
        '''
        return_value = None
        response_string = ''

        if values:
            payload = json.dumps(values).encode('utf8')
        else:
            payload = None

        if not self.opener:
            self.opener = urllib.request.build_opener()
            self.opener.addheaders = self.headers_list

            urllib.request.install_opener(self.opener)

        print('DEBUG: POST {}'.format(url))
        try:
            request = urllib.request.Request(url, payload)
            response = urllib.request.urlopen(request)
            response_bytes = response.read()
            response_string = response_bytes.decode('UTF-8', 'ignore')
            if response_string:
                return_value = json.loads(response_string, object_hook=from_json)
        except urllib.error.HTTPError as err:
            print('Error: Unable to fetch {}'.format(url))
            print(err)
            print(response_string)

        return return_value

    def _send_put(self, url, values=None, method="PUT"):
        """ Create a new resource using PUT method

        :param url: Confluence REST url
        :param values: values to upload in dictionary form
        :return: None
        """
        # Get url components
        url = urlparse(url)
        path = url.path

        if values:
            data = json.dumps(values)

        connection = http.client.HTTPSConnection(url.hostname, url.port)
        connection.request(method, path, data, headers=self.headers_dict)
        util.debug("{}:{}".format(method, url))
        response = connection.getresponse()
        print(response.status, response.reason)

        if response.code == http.client.OK:  # 200
            print("SUCCESS")
        elif method == "POST" and response.code == http.client.BAD_REQUEST:  # 400
            raise ConfluenceAlreadyExistException("A page already exists with the title in the space")
        else:
            raise Exception("ERROR [" + str(response.code) + "]: " + response.reason)

    # Finding Content
    def read_content(self, page_id, expand=None, url=None):
        """

        :param page_id:
        :param expand:
        :param url:
        :return:
        """
        values = dict()
        query = dict()
        page_id = str(page_id)

        url = self.base_url if not url else url
        url = '/'.join([url, page_id])

        if expand:
            query['expand'] = urllib.parse.quote_plus(expand)
        query = '?'.join(['{}={}'.format(k, v) for k, v in query.items()])

        url = ''.join([url, "?{}".format(query)])

        return self.send_get(url, values)

    def get_children(self, page_id, expand=None, url=None, limit=100):
        """

        :param page_id:
        :param expand:
        :param url:
        :return:
        """
        query = dict()
        values = {'limit': limit}
        page_id = str(page_id)

        url = self.base_url if not url else url
        url = '/'.join([url, page_id, 'child'])

        if expand:
            query['expand'] = urllib.parse.quote_plus(expand)
        query = '?'.join(['{}={}'.format(k, v) for k, v in query.items()])

        url = ''.join([url, "?{}".format(query)])

        return self.send_get(url, values)

    def search(self, space=CONFLUENCE_SPACE_DEFAULT, content=None, title=None, limit=25, url=None):
        """

        :param space:   Defined in CONFLUENCE_SPACE_DEFAULT
        :param content: page, comment, attachment
        :param title:   Do an exact search of the name
        :param limit:   Number of results to return
        :param url:
        :return:
        """
        values = dict()

        # We use a slightly different base for searches
        url = self.base_search_url if not url else url

        query = forge_cql(space, content, title)

        # Behavior modifiers
        values['limit'] = limit

        # Final url = query + behavior
        url = '/'.join([url, "?cql={}".format(query)])

        try:
            result = self.send_get(url, values)
        except urllib.error.HTTPError as http_error:
            print("Error: when searching for {}:{}".format(url, values))
            print(http_error)
            result = None

        return result

    # Manipulating content
    def create_child_page(self, title, ancestor_id, value, space=CONFLUENCE_SPACE_DEFAULT, url=None):
        """curl -u admin:admin -X POST -H 'Content-Type: application/json' -d'{"type":"page","title":"new page", "space":{"key":"TST"},"body":{"storage":{"value":"<p>This is <br/> a new page</p>","representation": "storage"}}}' http://localhost:8080/confluence/rest/api/content/ | python -mjson.tool

        :param title:
        :param ancestor_id:
        :param value:
        :param space:
        :param url:
        :return:
        """
        if not ancestor_id:
            raise PageNotFoundException('Parent page cannot be null')

        ancestor_id = str(ancestor_id)
        url = self.base_url if not url else url
        data = {
            "type": "page",
            "title": title,
            "ancestors": [
                {
                    "id": ancestor_id
                }
            ],
            "space": {
                "key": space
            },
            "body": {
                "storage": {
                    "value": value,
                    "representation": "storage"
                }
            }
        }

        self._send_put(url, data, method="POST")

        # Go to sleep 5 seconds so the cache can be refreshed
        time.sleep(5)

    def update_page(self, page_id, title, value, version, space=CONFLUENCE_SPACE_DEFAULT, url=None):
        """ For an existing page update its storage contents """
        page_id = str(page_id)
        url = self.base_url if not url else url
        url = '/'.join([url, page_id])

        # Fill in information to target the changes
        data = {
            "id": page_id,
            "type": "page",
            "title": title,
            "space": {
                "key": space
            },
            "body": {
                "storage": {
                    "value": value,
                    "representation": "storage"
                }
            },
            "version": {
                "number": version
            }
        }

        self._send_put(url, data)

    def create_attachment(self, page_id, multipart_form_data, url=None):
        """

        :param page_id:
        :param multipart_form_data:
        :param url:
        :return:
        """
        page_id = str(page_id)
        url = self.base_url if not url else url
        url = '/'.join([url, page_id, 'child', 'attachment'])

        import requests
        return requests.post(url, headers=self.headers_attachment_dict, verify=False, files=multipart_form_data)

    def update_attachment(self, page_id, attachment_id, multipart_form_data, url=None):
        """

        :param page_id:
        :param attachment_id:
        :param files:
        :param url:
        :return:
        """
        page_id = str(page_id)

        url = self.base_url if not url else url
        url = '/'.join([url, page_id, 'child', 'attachment', attachment_id, 'data'])

        import requests
        return requests.post(url, headers=self.headers_attachment_dict, verify=False, files=multipart_form_data)

    def get_attachment_url(self, page_id, url=None):
        """

        :param page_id:
        :param url:
        :return:
        """
        # curl -u admin:admin "http://localhost:8080/confluence/rest/api/content/1998856/child/attachment" | python -m json.tool
        # "_links": {
        #    "download": "/download/attachments/1998856/test.txt?version=1&modificationDate=1519985997040&api=v2",
        #    "self": "http://localhost:8080/confluence/rest/api/content/att1998865",
        #    "webui": "/display/dsada/new4+page?preview=%2F1998856%2F1998865%2Ftest.txt"
        # }
        values = dict()

        # Sanity checks
        if page_id:
            page_id = str(page_id)
        else:
            raise BaseException('Empty page_id provided')

        url = self.base_url if not url else url
        url = '/'.join([url, page_id, 'child', 'attachment'])

        return self.send_get(url, values)

    # User endpoint
    def get_user(self, username, url=None):
        """

        :param page_id:
        :param url:
        :return:
        """

        # curl --request GET \
        #   --url 'https://your-domain.atlassian.net/wiki/rest/api/user' \
        #   --user 'email@example.com:<api_token>' \
        #   --header 'Accept: application/json'
        query = dict(username=username)
        query = '?'.join(['{}={}'.format(k, v) for k, v in query.items()])

        url = self.base_user_url if not url else url
        url = '/'.join([url])

        # Append the query at the end
        url = ''.join([url, "?{}".format(query)])

        return self.send_get(url, {})
