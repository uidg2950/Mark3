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
# * Filename:   wiki/wikimedia.py
# *
# * Description:
# *
# *****************************************************************************
"""
import getpass
import os
import json
import urllib
import http.cookiejar

from cmlib.util import util
from cmlib.wiki.util import from_json
from cmlib.util.util import load_properties


class WikiMediaAPI:
    """ WikiMedia connector """

    def __init__(self):
        '''

        :return:
        '''
        self.user = getpass.getuser()
        try:
            self.domain = os.environ['USERDOMAIN']
        except KeyError:
            self.domain = 'AUTOMOTIVE-WAN'

        self.gerrit_host = util.gerrit_host
        self.base_url = util.gerrit_url
        self.base_wiki_url = util.wiki_url
        self.base_wiki_api_url = '{}/api.php'.format(self.base_wiki_url)

        home = r'C:\Users\{0}'.format(self.user) if os.name == 'nt' else os.path.expanduser('~')
        credentials_filename = os.path.normpath(os.path.join(home, r'.credentials/dpfil02'))
        properties = load_properties(credentials_filename)
        try:
            self.password = properties['password']
        except KeyError:
            raise KeyError('Credentials file is not set: {}'.format(credentials_filename))

        self.token = None
        self.opener = None

    def __enter__(self):
        '''

        :return:
        '''
        self.login()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        '''

        :param exc_type:
        :param exc_val:
        :param exc_tb:
        :return:
        '''
        return self

    def login(self):
        '''

        :return:
        '''
        # Login request
        values = dict(lgname=self.user, lgpassword=self.password, format='json', action='login')
        response = self._send_post(values)

        self.token = response
        values['lgtoken'] = self.token.token
        values['lgdomain'] = self.domain
        response = self._send_post(values)
        if response.result == 'Success':
            print('Authentication successful!')
        else:
            raise BaseException('Authentication Failed, you may want to check the credentials file')

        # Test retrieving the main page
        self.get_page('Main_Page')

    def _send_post(self, values=None, url=None):
        '''

        :param values:
        :param url:
        :return:
        '''
        if values:
            data = urllib.parse.urlencode(values)
            binary_data = data.encode('utf8')
            url = self.base_wiki_api_url
        else:
            binary_data = None

        if not self.opener:
            self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        request = urllib.request.Request(url, data=binary_data)

        try:
            response = self.opener.open(request)
        except Exception as err:
            print("Unexpected error:", err)
            exit(2)

        response_bytes = response.read()
        response_string = response_bytes.decode('UTF-8')

        if response_string[0] == '{':
            return_value = json.loads(response_string, object_hook=from_json)
        else:
            return_value = response_string

        return return_value

    def get_page(self, page_name):
        '''

        :param page_name:
        :return:
        '''
        url = '{}/index.php/{}'.format(self.base_wiki_url, page_name)

        print('get_page: {}'.format(url))
        return self._send_post(url=url)

    def edit_page(self, page_name, content):
        '''

        :param page_name:
        :param content:
        :return:
        '''
        # TODO: If the page doesn't exist yet on the server the error will
        # TODO: be 404, we still need to add the method to create a new page

        # get edit token
        values = dict(format='json', action='query', prop='info', titles=page_name, intoken='edit')
        response = self._send_post(values)
        edit_token = response.edittoken

        # save action
        values = dict(format='json', action='edit', title=page_name, token=edit_token, text=content)
        response = self._send_post(values)
