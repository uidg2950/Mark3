#!/usr/bin/python
# ******************************************************************************
# *
# * (c) 2013-2017 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:    gerrit_change_merged_report.py
# *
# * Description:To send the mail to the specified persons/lists.
# *             The mail will contain change log and change summary.
# ******************************************************************************
import codecs
import os
import sys

import datetime

from cmlib.util import encoding
from cmlib.util import util
from cmlib.notification.notify import ReportNotification

workspace = sys.argv[1]
release_id = sys.argv[2]
send_to = sys.argv[3]
gerrit_project = sys.argv[4]
gerrit_change_number = sys.argv[5]
gerrit_change_subject = sys.argv[6]

# Fixed name resources
git_change_summary_file = "change-summary.txt"
change_summary_path = os.path.join(workspace, git_change_summary_file)  # Check for base document
baseline_name = ':'.join([gerrit_project, gerrit_change_number])
timestamp_verbose = datetime.datetime.now().strftime("%c")
header = gerrit_change_subject

with codecs.open(change_summary_path, "r", encoding, 'ignore') as f:
    line = f.read()
with codecs.open(change_summary_path, "w", encoding, 'ignore') as f1:
    f1.write(line.replace('\n', '\r\n'))

util.header("generating email")
build_user = util.email_defaults['build_user']
build_user_email = util.email_defaults['build_user_email']

subject = "MC - [{}] {} {}".format(release_id, baseline_name, header)
notification = ReportNotification(build_user, build_user_email, send_to, change_summary_path, subject)
print(notification)
notification.send()