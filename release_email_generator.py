#!/usr/bin/python
# *****************************************************************************
# * 
# *  (c) 2013-2014 Continental Automotive Systems, Inc., all rights reserved
# * 
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from 
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *  
# *  Filename:     release_report_generator.py
# * 
# *  Description:
# *
# *  Revision History:
# * 
# *  CQ#    Author           Date          Description of Change(s)
# *  -----  -------------    ----------    ------------------------------------
# *         A. Quintero      01/09/2015    init version
# *         A. Quintero      12/10/2015    use properties from util
# *****************************************************************************

import os
import sys

from cmlib.util import util
from cmlib.util.util import header
from cmlib.notification.notify import ReleaseNotification
from cmlib.documents.build_report_release import ReleaseEmailDocument

try:
    buidir = os.environ['BUIDIR']
    scrdir = os.environ['SCRDIR']
    docdir = os.environ['DOCDIR']
except KeyError:
    raise BaseException("ERROR: environment not set")

# Parse args
release_name = sys.argv[1]  # e.g: Vehicle_Micro/1.0
baseline_name = sys.argv[2]  # e.g:BOLERO_PLATFORM_V00.10.06_MERGE15
build_status = sys.argv[3]   # e.g: 'created', ''released'
build_log_url = sys.argv[4]  # Url of the jenkins build
build_files_url = sys.argv[5]  # Has this to be the job name?
build_notes = sys.argv[6]  # Separated by double pipes
smtp_server = sys.argv[7]  # e.g: ZUDB931X.zu.mx.conti.de
send_to = sys.argv[8]  # csv with email addresses

release_name = release_name.split('/')[0]
if release_name.lower() == "tvip":
    configuration = release_name.lower() + "-release"
else:
    configuration = release_name

if os.name == 'nt':
    destination = r'\\' + os.environ['HOSTNAME']
    build_files_url = build_files_url.replace('D:', destination)
else:
    build_files_url = os.path.join(buidir, "name_of_the_job")

header("GENERATING DOCUMENT")
template_doc = os.path.join(".", r"cmlib/documents/email_template.html")

email_doc = ReleaseEmailDocument(template_doc, baseline_name, release_name, configuration)
email_doc.create_document(build_notes, build_log_url, build_files_url)
filename_path = email_doc.save_template(docdir)

# Now send the email.
header("GENERATING EMAIL")
build_user = util.email_defaults['build_user']
build_user_email = util.email_defaults['build_user_email']
notification = ReleaseNotification(build_user, build_user_email, send_to, filename_path, baseline_name, release_name, build_status)
print(notification)
notification.send()
