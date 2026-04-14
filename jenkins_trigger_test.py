#!/usr/bin/python
# *****************************************************************************
# *
# * (c) 2017 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     jenkins_trigger_test.py
# *
# * Description:  This python file launches the modem pipeline for each variant
# *
# ****************************************************************************
import sys
import re
import getpass
import socket
from cmlib.util import util
from cmlib.util.release import framework_releases
from cmlib.jenkins.query import JenkinsAPI

# command line arguments
release_id = sys.argv[1]
baseline_name = sys.argv[2]
build_files_url = sys.argv[3]
starter = sys.argv[4]

# Optional value for framework builds

if framework_releases.match(release_id):
    # If parameter is not provided let the script fail
    cas_target_hw = sys.argv[5]

# Fixed values
username = getpass.getuser()
hostname = socket.gethostname()
starter = "{}@{}: {}".format(username, hostname, starter)
domains = []    # This should be filled

parameters = {
    'RELEASE_ID': release_id,
    'BASELINE_NAME': baseline_name,
    'BUILD_FILES_URL': build_files_url,
    'cause': starter,
    'JobPriority': '1',
}

if release_id == 'otp-mdm9x28-sdk-constructor-2.y':
    domains = ['APP']
else:
    util.warning('No domains were defined for: {}'.format(release_id))

print('domains:', domains)

# parse the job name
release_id = re.sub('^otp-', '', release_id)    # Remove otp prefix
release_id = release_id.upper()                 # We need CAPITALS for our jobs
release_id = release_id.replace('.Y','Y')       # Replace trailing '.y'

if release_id == 'RH850':
    jobs = ['{1}-VUC-{0}-TEST'.format(release_id, domain) for domain in domains]
elif release_id == 'FRAMEWORK-2Y':  # SORRY
    parameters['CAS_TARGET_HW'] = cas_target_hw     # These jobs have another parameters to differentiate HW variants
    hw = cas_target_hw.upper()
    jobs = ['HTP-{domain}-{release}-{hw}-TEST'.format(release=release_id, domain=domain, hw=hw) for domain in domains]
else:
    jobs = ['HTP-{domain}-{release}-TEST'.format(release=release_id, domain=domain) for domain in domains]

util.header('Starting test jobs')
with JenkinsAPI() as jenkins_query:
    for job in jobs:
        print('Start {}'.format(job))
        jenkins_query.trigger_parametrized_job(job, parameters)
        print('Successfully started {}'.format(job))
