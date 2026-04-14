#!/usr/bin/python
# *****************************************************************************
# *
# * (c) 2017 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     jenkins_trigger_tvip.py
# *
# * Description:  This python file launches the modem pipeline for each variant
# *
# ****************************************************************************
import sys
from cmlib.util import util
from cmlib.jenkins.query import JenkinsAPI

# command line arguments
baseline_name = sys.argv[1]
scope = sys.argv[2]
build_config = sys.argv[3]
cas_branch = sys.argv[4]
send_to = sys.argv[5]

# Fixed values
build_notes = starter = 'Auto configured build with {} configuration'.format(cas_branch)

parameters = {
    'BASELINE_NAME': baseline_name,
    'BUILD_CONFIG': build_config,
    'BUILD_NOTES': build_notes,
    'CAS_BRANCH': cas_branch,
    'SCOPE': scope,
    'SEND_TO': send_to,
    'cause': starter,
}
# parse the job name
jobs = ('TVIP_VUC_{}_CC'.format(build_config.upper()),)

util.header('Starting test jobs')
with JenkinsAPI() as jenkins_query:
    for job in jobs:
        print('Start {}'.format(job))
        jenkins_query.trigger_parametrized_job(job, parameters)
