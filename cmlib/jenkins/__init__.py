#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2016-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename: __init__
# *
# * Description: Module helpers for jenkins
# *
# *****************************************************************************
"""

import re
gerrit_trigger_coordinates = 'com.sonyericsson.hudson.plugins.gerrit.trigger.hudsontrigger.GerritTrigger'
jenkins_ci_jobs_deployment_blacklist = [ 'HTP-APP-MDM9X40-2Y-CI', 'HTP-APP-MDM9X50-OPENSSL-2Y-CI']
jenkins_ci_jobs_blacklist = jenkins_ci_jobs_deployment_blacklist + [
    'HTP-APP-MDM9X28-AIVC-2Y-CI',       # This project is being monitored by a separate job
    'HTP-APP-MDM9X28-AIVC-SOP2-2Y-CI',  # This project is being monitored by a separate job
]

jenkins_ci_job_pattern = re.compile('^HTP-APP-.+-CI$')
jenkins_monitor_job_name_pattern = re.compile('^HTP-APP-.+-MC$')
jenkins_master_job_name = re.compile('^HTP-(CREATED-|MERGED-)?CI$')

# Variables used for HTP-CI branches analysis
master_add = 'master_add'     # Used in dict() to store revisions to be added to HTP-CI job config
master_remove = 'master_rem'  # Used in dict() to store revisions to be removed to HTP-CI job config
master_branch = 'master'      # Used in dict() to store job configurations for HTP-CI analysis
