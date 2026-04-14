"""*******************************************************************************************
# *
# * (c) 2022 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     verify_M4_tag_DB.py
# *
# * Description:  This python file is executed by jenkins_trigger_M4_baseline.py
# * and jenkins_trigger_M4_tag.py
# *
# * Documentation:
# * https://confluence-iic.zone2.agileci.conti.de/display/TP/How+to+create+an+M4+baseline
# *
# *   Revision History:
# *
# *   Jira#       Author           Date          Description of Change(s)
# *   -----     -------------    ----------   ------------------------------------------
# *  TP-61149   Stefany Garcia   08/10/2021    init version.
# *
# **********************************************************************************************
"""

import sys
import datetime
import requests
from cmlib.django import RELEASE_PLAN_DB_URL
from cmlib.util.request import http_request


class VerifyM4tag:
    """ VerifyM4tag class """

    def __init__(self, line, tag_date, product_line):
        """ param line: Release line
            tag_date: Date for the baseline to request
            product_line: to indicate whether IMXM4 or IMXEB
         """
        if tag_date == "":
            tag_date = datetime.date.today()
        self.baselines_date = tag_date
        self.line = line
        self.product_line = product_line

    def get_tag(self):
        """ function that returns the tag corresponding to the Release line """
        tag = ''
        get_request = self.get_release_plan_db()
        baselines = get_request.json()
        for baseline in baselines:
            tvip_labels = baseline['tvip_labels']
            for tvip_label in tvip_labels:
                if  self.product_line in tvip_label:
                    tag = tvip_label
        return tag

    def get_release_plan_db(self):
        """ function that connects to BD """
        url = '{}?build_date={}&line={}'.format(RELEASE_PLAN_DB_URL, self.baselines_date, self.line)
        print(url)
        try:
            get_request = http_request(url, "GET")
        except requests.HTTPError as http_error:
            print(http_error)
            sys.exit(1)
        return get_request
