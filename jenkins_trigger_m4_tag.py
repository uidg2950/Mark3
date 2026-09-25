#!/usr/bin/python
""" **********************************************************************************************
# *
# * (c) 2021 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     jenkins_trigger_M4_tag.py
# *
# * Description:  This python file is executed every working day to create an M4 tag;
# * To create the tag in Gerrit
# *
# * Documentation:
# * https://confluence-iic.zone2.agileci.conti.de/display/TP/How+to+create+an+M4+baseline
# * Job: M4 baseline trigger
# *
# *   Revision History:
# *
# *   Jira#       Author           Date          Description of Change(s)
# *   -----     -------------    ----------   ------------------------------------------
# *  TP-61149   Stefany Garcia   08/10/2021    init version.
# *
# **********************************************************************************************
"""

import datetime
from cmlib.jenkins.query import JenkinsAPI
from cmlib.django import verify_m4_tag_db

tag_date = datetime.date.today()
LINE = "otp-imx8-3.y"
tvip_label = verify_m4_tag_db.VerifyM4tag(LINE, tag_date).get_tag()
print(tvip_label)

if tvip_label != "":
    parameters = {
        'VUC_TAG': tvip_label,
    }
    # Jenkins Job
    JOB = "TVIP-VUC-BUILD-WEEKLY"

    with JenkinsAPI() as jenkins_query:
        # make sure you have checked the checkbox in the Jenkins job to trigger build remotely
        jenkins_query.trigger_parametrized_job(JOB, parameters)
