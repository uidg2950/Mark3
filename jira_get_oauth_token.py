#!/usr/bin/python
# *****************************************************************************
# *
# * (c) 2017-2020 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename: jira_get_oauth_token.py
# *
# *
# * Description:
# *       THIS IS NOT INTENDED TO RUN IN ANY AUTOMATION
# *       Based on the file provided by Derek Nguyen
# *
# *       The purpose of this script is to get the access "token" and "secret"
# *       needed to access the application link in JIRA named "Python_JIRA"
# *       for automation tools and testing.
# *
# *       The following python modules are needed:
# *       sudo pip3 install PyJWT --extra-index-url https://pypi.python.org/pypi/PyJWT/1.4.1
# *       sudo pip3 install cryptography
# *****************************************************************************
from cmlib.jira.util import jira_server
from oauthlib.oauth1 import SIGNATURE_RSA
from requests_oauthlib import OAuth1
from urllib.parse import parse_qs

import os
import requests


def read(file_path):
    """ Read a file and return it's contents. """
    with open(file_path) as f:
        return f.read()

USER = 'USERNAME' if os.name == 'nt' else 'USER'
home = os.environ['USERPROFILE'] if os.name == 'nt' else os.path.expanduser('~')

pem_filename = os.path.normpath(os.path.join(home, r'.ssh/jira.pem'))
RSA_KEY = read(pem_filename)

consumer_key = 'python_jira'
client_secret = 'python_jira_secret'

request_token_url = '{}/plugins/servlet/oauth/request-token'.format(jira_server)
base_authorization_url = '{}/plugins/servlet/oauth/authorize'.format(jira_server)
access_token_url = '{}/plugins/servlet/oauth/access-token'.format(jira_server)

oauth = OAuth1(consumer_key, client_secret=client_secret, signature_type='auth_header', signature_method=SIGNATURE_RSA, rsa_key=RSA_KEY)
r = requests.post(url=request_token_url, auth=oauth)
credentials = parse_qs(r.content.decode())
resource_owner_key = credentials.get('oauth_token')[0]
resource_owner_secret = credentials.get('oauth_token_secret')[0]
print('resource owner key is ' + resource_owner_key)
print('resource owner secret is ' + resource_owner_secret)

authorize_url = base_authorization_url + '?oauth_token='
authorize_url = authorize_url + resource_owner_key
print('Please go here and authorize,', authorize_url)
verifier = input('Please input the verifier: ')

#oauth = OAuth1Session(consumer_key, signature_type='auth_header', signature_method=SIGNATURE_RSA, rsa_key=RSA_KEY, resource_owner_key=resource_owner_key, resource_owner_secret=resource_owner_secret, verifier=verifier)

oauth = OAuth1(consumer_key, client_secret=client_secret, resource_owner_key=resource_owner_key, resource_owner_secret=resource_owner_secret, verifier=verifier, signature_type='auth_header', signature_method=SIGNATURE_RSA, rsa_key=RSA_KEY)
r = requests.post(url=access_token_url, auth=oauth)
#print(r.content)
credentials = parse_qs(r.content.decode())
resource_owner_key = credentials.get('oauth_token')[0]
resource_owner_secret = credentials.get('oauth_token_secret')[0]
print('oauth access token is:')
print(resource_owner_key)
print('oauth access token secret is:')
print(resource_owner_secret)
