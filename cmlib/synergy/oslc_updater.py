#!/usr/bin/python
# *****************************************************************************
# *
# * (c) 2016 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     oslc_updated.py
# *
# * Description:  This python file a given field from a given Change Synergy
# *               ticket with a given value. The ticket must be modifiable
# *               at TP_Dpk database
# *
# *****************************************************************************
import base64
import getpass
import http
import os
import json
import urllib.request
from urllib.parse import urlparse

from cmlib.util.util import load_properties
from cmlib.util import util


class CSUpdate:
    """ """

    def __init__(self):
        '''

        :return:
        '''
        self.user = getpass.getuser()

        home = r'C:\Users\{0}'.format(self.user) if os.name == 'nt' else os.path.expanduser('~')
        credentials_filename = os.path.normpath(os.path.join(home, r'.credentials/dpkw091x'))
        properties = load_properties(credentials_filename)

        try:
            self.user  = properties['username']
            self.password = properties['password']
        except KeyError:
            raise KeyError('Credentials file is not set: {}'.format(credentials_filename))

        auth_header = ':'.join([self.user, self.password])
        auth_header = base64.b64encode(auth_header.encode('utf-8'))
        self.headers = {'Authorization': 'Basic ' + auth_header.decode(), 'Content-Type': 'application/json'}

    def _send_put(self, url, values=None):

        # Get url components
        url = urlparse(url)
        path = url.path

        if values:
            data = json.dumps(values)

        conn = http.client.HTTPConnection(url.hostname, url.port)
        conn.request("PUT", path, data, headers=self.headers)
        response = conn.getresponse()
        print(response.status, response.reason)

        if response.code == http.client.OK:  # 200
            util.debug("SUCCESS")
        else:
            util.debug("ERROR: " + response.reason)

    def update_field(self, field, ticket, value):

        ticket = urllib.parse.quote(ticket)
        url = util.cs_oslc_url + ticket

        keyCSAttribute = 'change:{}'.format(field)
        data = {keyCSAttribute: value}

        return self._send_put(url, data)

#End class CSUpdate():
