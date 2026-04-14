#!/usr/bin/python
# *****************************************************************************
# *
# * (c) 2018 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     jenkins_trigger_job.py
# *
# * Description:  This python file launches any Jenkins job with parameters
# *               checking if folder hierarchy changes in Jenkins.
# * Features:
# * -Job name to trigger is required as first parameter without spaces.
# * -Use '=' as token to indicate VAR_NAME=var_value to pass all parameters.
# * -Use spaces to separate one tuple VAR_NAME=var_value to another.
# *
# ****************************************************************************
import sys
import getpass
import socket
from cmlib.util import util
from cmlib.jenkins.query import JenkinsAPI

# command line arguments
job_name = sys.argv[1]  # Job name to trigger. Ex: HTP-APP-MDM9X28-2Y-BUILD
parameters = {}         # Use '=' as token. Ex: BASELINE_NAME=otp-mdm9x28-2.y_JENKINS_1639

# Fixed values
try:
    username = getpass.getuser()
    hostname = socket.gethostname()
except Exception as err:
    print('Warning: Unable to fill starter information; ', err)
else:
    job_name_cause = util.get_job_name()
    starter = "{}@{}: {}".format(username, hostname, job_name_cause)
    parameters['cause']=starter

print("Running with parameters:")
# Convert list into dictionary
for arg in sys.argv[2:]:
    key, value = arg.split('=')
    parameters.update({key: value})
print(parameters)

util.header('Starting test jobs')
with JenkinsAPI() as jenkins_query:
    print('Start {}'.format(job_name))
    jenkins_query.trigger_parametrized_job(job_name, parameters)
    print('Successfully started {}'.format(job_name))
