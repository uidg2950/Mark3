#!/usr/bin/python
# *****************************************************************************
# *
# *  (c) 2016-2024 Continental Automotive Systems, Inc., all rights reserved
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

baseline_name = sys.argv[1]     # New Baseline ID
otp_baseline = sys.argv[2]      # OTP Baseline used
external_branch = sys.argv[3]   # Branch for External Package (conti-dcm)
cas_target_hw = sys.argv[4]     # CAS_TARGET_HW (e.g. ford-na)
flavor = sys.argv[5]
send_to = sys.argv[6]

# set P make build parameter
# set P make build parameter
p_param = ''
if flavor ==  'prod':
    p_param = 'P=1'
elif flavor == 'devel':
    p_param = 'P=0'

#references
build_user = util.email_defaults['build_user']
build_user_email = util.email_defaults['build_user_email']
subject = ("%s PD SW is now available" % baseline_name.upper())

# header template
header = '''Hi All

New PD Baseline is now available:

New Version: {0}
otp baseline: {1}
conti-dcm branch: {2}
'''.format(baseline_name,otp_baseline,external_branch)

# signature template
signature = '''_______________________________________________________
Best regards / Mit Freundlichen Grüßen/ Saludos cordiales
Sent by: Jenkins Automation User
Please do not reply to this message, contact 07_WW_MG_TP_INT instead
'''

#file name
fb3_report = "fb3_report.txt"

# type of body & header
if 'JENKINS' in baseline_name :
    # email subject for Unofficial PD Build
    subject = ('FORD-NA-3.Y Unofficial build SW was successful')
    # header changes for Unofficial PD Build
    baseline_id = baseline_name.split("_")[2] # Number of build
    # change of first line
    header = header.replace('New PD Baseline is now available','Daily build number {0} was successful!!'.format(baseline_id))
    # removing "New Version"
    header = header.replace('New Version: {0}'.format(baseline_name),'Description:')
    # body for Unofficial PD Build
    body = '''
If you want to trigger an official release, please go to:

http://dpvx017x.dp.us.conti.de/job/FORD-NA-3Y/


NOTE: You will need to set the new version ID to be created

'''
else:
    # body for official PD build
    body = '''Commands:
$ repo init -u buic-scm:p1/project/{0}/manifest -b {1} -g all
$ repo sync
$ make {4} CAS_TARGET_HW={2}
$ export CAS_EXTERNAL_PACKAGE_PATH=<WORKAREA>/soc/PRJ_SOC/ford/     *branch: {3}
$ make image {4} V=1
'''.format(baseline_name.split("-")[0], baseline_name, cas_target_hw, external_branch, p_param)


# creating final email notification
final_notification = '''
{header}
{body}
{signature}
'''.format(header=header,body=body,signature=signature)

# writing email notification
with open (fb3_report,"w") as result:
    result.writelines(final_notification)


# sending notification
notification = ReportNotification(build_user, build_user_email, send_to, fb3_report , subject)
print(notification)
notification.send()
