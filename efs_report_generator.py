#!/usr/bin/python
# *****************************************************************************
# *
# * (c) 2016-2023 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     efs_report_generator.py
# *
# * Description:  efs notifications for
# *
# *****************************************************************************

import os
import sys

from cmlib.util.util import DEFAULT_GERRIT_SERVER_SUFFIX
from cmlib.util import util, shared_drive
from cmlib.notification.notify import ReportNotification

try:
    buidir = os.environ['BUIDIR']
    scrdir = os.environ['SCRDIR']
    docdir = os.environ['DOCDIR']
except KeyError:
    raise BaseException("ERROR: environment not set")

release_id = sys.argv[1]
baseline = sys.argv[2]
gerrit_change_number = sys.argv[3]
gerrit_patchset_number = sys.argv[4]
gerrit_branch = sys.argv[5]
gerrit_event_type = sys.argv[6]
send_to = sys.argv[7]

efs_files = r"\\{}\builds\DSU\HTP_MODEM_EFS_BUILD\{}\{}".format(shared_drive, gerrit_change_number, gerrit_patchset_number)
patchset_url = "https://buic-scm-{}.automotive-wan.com:8443/#/c/{}/{}".format(
    DEFAULT_GERRIT_SERVER_SUFFIX,
    gerrit_change_number,
    gerrit_patchset_number)
link_branch = r"https://buic-scm-{}.automotive-wan.com:8443/gitweb?p=p1%2Fpackage%2Fqualcomm%2Fqcom-mdm9x15-modem-efs-bin.git;a=shortlog;h=refs%2Fheads%2F{}".format(
    DEFAULT_GERRIT_SERVER_SUFFIX,
    gerrit_branch)

util.header("Generating document")
if gerrit_event_type == "change-merged":
    text = """{}\n was merged in 
    	  The EFS image generated was merged in:\n
    	  {}
          """.format(patchset_url, link_branch)
else:
    text = """I'd like you to do a code review.  Please visit:\n
              {}\n
    	  The EFS image generated with this change can be found in:\n
    	  {}
          """.format(patchset_url, efs_files)

report_path="report.txt"
report = open(report_path,'w')
report.write(text)
report.close()

util.header("Generating email")
build_user = util.email_defaults['build_user']
build_user_email = util.email_defaults['build_user_email']

if gerrit_event_type == "change-merged":
    subject = "{release} - EFS built: {gerrit_change}/{gerrit_patchset} was merged"
else:
    subject = "{release} - EFS built: {gerrit_change}/{gerrit_patchset}"
subject = subject.format(release=release_id, baseline=baseline, gerrit_change=gerrit_change_number,gerrit_patchset=gerrit_patchset_number)
notification = ReportNotification(build_user, build_user_email, send_to, report_path, subject)
print(notification)
notification.send()
