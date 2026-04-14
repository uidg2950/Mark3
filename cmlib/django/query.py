#!/usr/bin/python
"""
# *****************************************************************************
# *
# *  (c) 2021 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename: django/query.py
# *
# *****************************************************************************
"""
import json
import urllib
from urllib.request import build_opener

from cmlib.django import REVISIONS_DB_URL
from cmlib.django.revisions import from_json
from cmlib.object import TelematicsObject

MAX_RETRIES = 5
SLEEP_TIME_SECONDS = 5


class DjangoQuery(TelematicsObject):
    """ Handles the HTTP REST queries """

    def __init__(self, url=None):
        """ """
        self.url = url if url else REVISIONS_DB_URL

        self.opener = None
        self.headers = []
        self.max_retries = MAX_RETRIES
        self.sleep_time_seconds = SLEEP_TIME_SECONDS

    def opener_install(self):
        """ Abstracts the generation of headers """
        self.opener = build_opener()
        self.opener.addheaders = self.headers
        # Now all calls to urllib.request.urlopen use our opener.
        urllib.request.install_opener(self.opener)

    def send_get(self, url=None, data=None, hook=from_json):
        """ GET """
        return_value = None
        url = url if url else self.url

        last_exception = None

        if data:
            data_encoded = urllib.parse.urlencode(data)
            url = '?'.join([url, data_encoded])

        if not self.opener:
            self.opener_install()

        # use the opener to fetch a URL
        print('DEBUG: GET {}'.format(url))

        try:
            response = self.opener.open(url)
        except urllib.error.HTTPError as http_error:
            print(http_error)
            last_exception = http_error

        if last_exception:
            raise last_exception

        content_type = response.headers['Content-Type']

        if 'application/json' in content_type:
            response_bytes = response.read()
            response_string = response_bytes.decode('UTF-8', 'ignore')
            return_value = json.loads(response_string, object_hook=hook)

        return return_value

    def send_post(self, url=None, data=None, cls=None):
        """ POST

        @param url: Entry Point
        @param data: Dictionary to be dumped as JSON
        @param cls:  Encoder in case the data is not serializable
        @return:
        """
        url = url if url else self.url
        payload = json.dumps(data, cls=cls).encode('utf8') if data else None

        if not self.opener:
            self.opener_install()

        print('DEBUG: POST {}'.format(url))

        try:
            request = urllib.request.Request(url, payload)
            response = urllib.request.urlopen(request)
            print(response.code)
        except urllib.error.HTTPError as http_error:
            print(http_error)
            raise http_error
