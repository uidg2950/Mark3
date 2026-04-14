#!/usr/bin/python
""" ********************************************************************************************
# *
# * (c) 2021 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     jenkins_trigger_M4_baseline.py
# *
# * Description:  This python file is executed every working day to create an M4 baseline;
# * This script is executed after running the "jenkins_trigger_M4_tag.py" script or tag has been
# * successfully placed in repository
# *
# * Documentation:
# * https://confluence-iic.zone2.agileci.conti.de/display/TP/How+to+create+an+M4+baseline
# * Job: M4 baseline trigger
# *
# *   Revision History:
# *
# *   Jira#       Author           Date          Description of Change(s)
# *   -----     -------------    ----------   -------------------------------
# *  TP-61149   Stefany Garcia   08/10/2021    init version.
# *
# ********************************************************************************************
"""
import datetime
from cmlib.jenkins.query import JenkinsAPI
from cmlib.gerrit.command import GerritCommand
from cmlib.django import verify_m4_tag_db


def main():
    """main function"""
    product_line = 'IMXM4'
    previous_days = 0
    job = "XL_BLD"  # Jenkins Job
    parameters = ""
    line = "otp-imx8-3.y"
    project = "p1/package/conti/conti-tvip-microsar"
    tag_date = datetime.date.today()
    gerrit_command = GerritCommand()
    list_tags = gerrit_command.list_tags(project)

    while parameters == "" and previous_days != 7:
        previous_days = previous_days + 1
        tag_date = date_of_last_tag(tag_date)
        tvip_label = "refs/tags/" + verify_m4_tag_db.VerifyM4tag(line, tag_date, product_line).get_tag()
        for tag_information in list_tags.__reversed__():
            if tvip_label == tag_information["ref"]:
                old_tag = tag_information['ref'].replace("refs/tags/", "")
                parameters = {
                    'SCOPE': "public",
                    'PREVIOUS_BASELINE': old_tag,
                }

                break

    if parameters != "":
        print(parameters)
        with JenkinsAPI() as jenkins_query:
            # make sure you have checked the checkbox in Jenkins job to trigger build remotely
            jenkins_query.trigger_parametrized_job(job, parameters)

    else:
        print("Warning: No tvip label found")


def date_of_last_tag(date):
    """ Yesterday's date"""
    shift = datetime.timedelta(max(1, (date.weekday() + 6) % 7 - 3))
    tag_date = date - shift
    return tag_date


if __name__ == "__main__":
    main()
