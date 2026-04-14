#!/usr/bin/python
# *****************************************************************************
# *
# *  (c) 2016 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename: build_pd_email_generator.py
# *
# *   Revision History:
# *
# *  CQ#    Author           Date          Description of Change(s)
# *  -----  -------------    ----------    ------------------------------------
# *         Julian Garcia    02/23/2017    Init version
# *         Julian Garcia    02/24/2017    ford_b3_list creation
# *         Julian Garcia    03/13/2017    Body for Unofficial releases
# *****************************************************************************

import sys
from cmlib.notification.notify import ReportNotification
from cmlib.util import util
from cmlib.confluence import CONFLUENCE_URL

baseline_name = sys.argv[1]     # New Baseline ID
build_status = sys.argv[2]
cas_target_hw = sys.argv[3]     # CAS_TARGET_HW (e.g. ford-na)
build_log_url = sys.argv[4]
send_to = sys.argv[5]           # Email List

#references
build_user = util.email_defaults['build_user']
build_user_email = util.email_defaults['build_user_email']
subject = ("New SDK Constructor is now available - Updated according to %s" % baseline_name.upper())

# header template
header = '''Hi All

A new SDK Constructor is now available:

Based on:  {0} baseline
'''.format(baseline_name)

# signature template
signature = '''_______________________________________________________
Best regards / Mit Freundlichen Grüßen/ Saludos cordiales
Sent by: Jenkins Automation User
Please do not reply to this message, contact 07_WW_MG_TP_INT instead
'''

#file name
sdk_report = "sdk_c.txt"

# type of body & header
if 'success' not in build_status:
    subject = ('SDK Constructor update has FAILED')

    header = header.replace('A new SDK Constructor is now available:','SDK Constructor update was not successful!!')
    # body for Unofficial PD Build
    body = '''
You can find the execution logs in:

URL: {}

'''.format(build_log_url)
else:
    # body for official PD build
    body = '''For further information about the use of this new SDK Constructor please go to:

    {}/display/TP/SDK+%28Software+Development+Kit%29+for+Product+Development
'''.format(CONFLUENCE_URL)

# creating final email notification
final_notification = '''
{header}
{body}
{signature}
'''.format(header=header,body=body,signature=signature)

# writing email notification
with open(sdk_report, "w") as result:
    result.writelines(final_notification)


# sending notification
notification = ReportNotification(build_user, build_user_email, send_to, sdk_report , subject)
print(notification)
notification.send()
