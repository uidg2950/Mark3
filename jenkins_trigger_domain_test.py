#!/usr/bin/python
# *****************************************************************************
# *
# * (c) 2018 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     jenkins_trigger_domain_test.py
# *
# * Description:  This python file launches the test pipeline for each domain package
# *
# ****************************************************************************
import sys
import time
import getpass
import socket
from cmlib.util import util
from cmlib.jenkins.query import JenkinsAPI

# command line arguments
from cmlib.util.release import bell_releases

release_id = sys.argv[1]            # e.g: otp-mdm9x28-2.y
baseline_name = sys.argv[2]         # e.g: otp-mdm9x28-2.30.1.0
build_files_url = sys.argv[3]       # e.g: /u01/app/jenkins/workspace/HTP_BASE_BUILD
starter = sys.argv[4]               # e.g: HTP-APP-MDM9X28-2Y-BUILD

# Fixed values
username = getpass.getuser()
hostname = socket.gethostname()
localtime = time.localtime(time.time())
starter = "{}@{}: {}".format(username, hostname, starter)
domains = []    # This should be filled

parameters = {
    'RELEASE_ID': release_id,
    'BASELINE_NAME': baseline_name,
    'BUILD_FILES_URL': build_files_url,
    'cause': starter,
    'JobPriority': '1',
    'DOMAIN_PACKAGE': ''
}

if bell_releases.match(release_id):
    domains = {'APPFW':     ['conti-apm', 'conti-time-mgr', 'conti-swl', 'conti-debug-console'],
               'INFRA':     ['conti-power-mgr', 'conti-ipc', 'conti-persistence', 'conti-tp-common'],
               'MODEMAPP':  [],
               'MODEMLLEV': [],
               'SECLO':     ['conti-location-mgr', 'conti-openssl-engine'],
               'SOCLL':     ['conti-libcas-hal'],
               }
elif release_id == 'Tvip':
    domains = {'TVIP':      ['conti-tvip-vuc']}
else:
    domains = {}

print('domains', list(domains.keys()))

util.header('Starting test jobs')
with JenkinsAPI() as jenkins_query:
    for domain in domains:
        if domains[domain]:
            parameters.update({'DOMAIN_PACKAGE': ", ".join(domains[domain])})
            job = 'HTP-{0}-GERRIT-TEST'.format(domain)
            print('Start {}'.format(job))
            print(parameters)
            jenkins_query.trigger_parametrized_job(job, parameters)
            print('Successfully started {}'.format(job))
