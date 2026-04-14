#!/usr/bin/python
# *****************************************************************************
# *
# * (c) 2016 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:  jenkins_trigger_modem.py
# *
# * Description:  This python file launches the modem pipeline for each variant
# *
# ****************************************************************************
import sys
from cmlib.util import util
from cmlib.jenkins.query import JenkinsAPI

# command line arguments
release_id = sys.argv[1]
cas_target_hw = sys.argv[2]
build_rpm = sys.argv[3] if len(sys.argv) > 3 else "true"
push_results = sys.argv[4] if len(sys.argv) > 4 else "false"
send_to = sys.argv[5] if len(sys.argv) > 5 else "Antonio.Quintero"

parameters = {
    'RELEASE_ID': release_id,
    'BUILD_RPM': build_rpm,
    'PUSH_RESULTS': push_results,
    'SEND_TO': send_to,
}

# parse the job name
release_id = release_id.split('-')[-1]
release_id = release_id.upper().replace('.', '')
if cas_target_hw != 'generic':
    cas_target_hw = cas_target_hw.upper()
    job = 'HTP-MODEM-{0}-{1}-BUILD'.format(cas_target_hw, release_id)
else:
    job = 'HTP-MODEM-{0}-BUILD'.format(release_id)

util.header('Starting test jobs')
with JenkinsAPI() as jenkins_query:
    print('Start {}'.format(job))
    jenkins_query.trigger_parametrized_job(job, parameters)
