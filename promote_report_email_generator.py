#!/usr/bin/python
# *****************************************************************************
# *
# *  (c) 2019 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename: promote_remote_email_generator.py
# *
# *   Description: email notification from promotion's status.
# *
# *   Revision History:
# *
# *  CQ#       Author           Date          Description of Change(s)
# *  --------  -------------    ----------    ------------------------------------
# *  TP-38215  Julian Garcia    02/01/2019    Init version
# *
# *****************************************************************************

import sys
import os
from cmlib.notification.notify import ReportNotification
from cmlib.util import util

workspace = sys.argv[1]
build_number = sys.argv[2]                                          # Wrapper Build Number
send_to = sys.argv[3]                                               # Default Email List

# Parameter's checkpoint
# Notification
if send_to == "-":
    send_to = "07_ww_mg_tp_int"
# Report
job_name = util.get_job_name()
properties_file = '{}/{}.properties'.format(workspace,job_name)
if os.path.isfile(properties_file):
    jpf = open(properties_file,"r")
    for ljpf in jpf:
        if 'REPORT_FILE' in ljpf:
            report_file = ljpf
            report_file = report_file.split('=')[-1]
            report_file = report_file.split('/')[-1]
            report_file = report_file.strip()

    if not os.path.isfile(report_file):
        util.warning("{} FILE NOT FOUND".format(report_file), error=True)
else:
    util.warning("{} FILE NOT FOUND".format(properties_file), error=True)


# F(n) Prepend
def prepend(filename, line):
    with open(filename, 'r+') as f:
        content = f.read()
        f.seek(0, 0)
        f.write(line + '\n\n' + content)
        f.close()

# End of email
further_info = '''
For further information:
    https://buic-jenkins-dpk-1.automotive-wan.com/job/Telematics/job/{}/{}
'''.format(job_name,build_number)

# Templates
signature = '''
_______________________________________________________
Best regards / Mit Freundlichen Grüßen/ Saludos cordiales
Sent by: Jenkins Automation User
Please do not reply to this message, contact 07_WW_MG_TP_INT instead
'''

# References
build_user = util.email_defaults['build_user']
build_user_email = util.email_defaults['build_user_email']

############## Creating e-mail
# Hi!
prepend(report_file,"Here are the report's details:")

# Adding Signature
report = open(report_file,"a")                  # Append to
report.write(further_info)
report.write(signature)
report.close()

# Decision as Subject
report = open(report_file,"r")                  # Reading
for line in report:
    if 'DECISION' in line:
        verdict=line
report.close()

subject=verdict.split(":")[1]
subject=subject.strip()
subject = ("{}".format(subject.upper()))        # The subject is created from the DECISION
##############

# sending notification
notification = ReportNotification(build_user, build_user_email, send_to, report_file, subject)
print(notification)
notification.send()
