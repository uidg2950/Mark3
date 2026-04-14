#!/usr/bin/python
""" **********************************************************************************************
# *
# * (c) 2022 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     jenkins_trigger_M4_tag.py
# *
# * Description:  This python file is executed to create the M4 tag for EB or Vector;
# * To create the tag in Gerrit
# *
# * Documentation for Vector:
# * https://confluence-iic.zone2.agileci.conti.de/display/TP/How+to+create+an+M4+baseline
# * Job: M4 baseline trigger
# *
# * Documentation for EB:
# * https://confluence-iic.zone2.agileci.conti.de/display/TP/How+to+create+a+baseline+for+Elektrobit
# *
# **********************************************************************************************
"""

import sys
import datetime
from cmlib.jenkins.query import JenkinsAPI
from cmlib.django import verify_m4_tag_db

# Parameter PRODUCT_LINE to indicate whether EB or M4 (Vector)
# Parameter LINE to indicate the line in the DB
# 1° combination: PRODUCT_LINE: IMXM4  LINE: otp-imx8-3.y
# 2° combination: PRODUCT_LINE: IMXEB  LINE: otp-imx8-3.y
try:
    PRODUCT_LINE = sys.argv[1]
    LINE = sys.argv[2]
except Exception as ex:
    raise BaseException('Error missing parameters') from ex

tag_date = datetime.date.today()
tvip_label = verify_m4_tag_db.VerifyM4tag(LINE, tag_date, PRODUCT_LINE).get_tag()
print(tvip_label)

if PRODUCT_LINE in tvip_label:
    if PRODUCT_LINE == 'IMXEB':
        parameters = {
            'SCOPE': 'public',
            'NEW_VERSION': tvip_label
        }
        # Jenkins Job
        JOB = "TVIP_IMXEB_XL_BUILD"

    elif PRODUCT_LINE == 'IMXM4':
        parameters = {
            'VUC_TAG': tvip_label,
        }
        # Jenkins Job
        JOB = "TVIP-VUC-BUILD-WEEKLY"


    with JenkinsAPI() as jenkins_query:
        # make sure you have checked the checkbox in the Jenkins job to trigger build remotely
        jenkins_query.trigger_parametrized_job(JOB, parameters)
