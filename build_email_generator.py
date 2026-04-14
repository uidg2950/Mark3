#!/usr/bin/python
"""
# ******************************************************************************
# *
# *  (c) 2013-2020 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename:     build_email_generator.py
# *
# *  Description:   Creates and Sends the Build email notification
# *
# ******************************************************************************
"""
import os
import sys

from cmlib.util import util
from cmlib.util.util import header, is_otp
from cmlib.notification.notify import BuildNotification
from cmlib.documents.build_report_ctp import CTPEmailDocument
from cmlib.documents.build_report_etp import ETPEmailDocument
from cmlib.documents.build_report_otp import OTPEmailDocument

# Prepare environment
try:
    DOCDIR = os.environ['DOCDIR']
except KeyError:
    raise BaseException("ERROR: environment not set")


def main():
    """Entry point """
    # Parse args
    release_id = sys.argv[1]
    baseline_name = sys.argv[2]
    build_log_url = sys.argv[3]
    build_files_url = sys.argv[4]
    build_notes = sys.argv[5]
    send_to = sys.argv[6]

    release_id = release_id.split('/')[0]
    if len(sys.argv) > 7:
        configuration = "failed" if sys.argv[7].lower() != "success" else sys.argv[7]
    else:
        configuration = release_id.lower()

    if 'D:' in build_files_url:
        destination = r'\\ZUD1080G'  # SHAME ON YOU!
        build_files_url = build_files_url.replace('D:', destination)

    header("GENERATING DOCUMENT")
    template_doc = util.find_path(util.cmlib_dir, 'email_template.html')
    attachment_path = None

    if is_otp(release_id):
        email_doc = OTPEmailDocument(template_doc, baseline_name, release_id, configuration)
    elif 'tvip' in release_id.lower():
        email_doc = ETPEmailDocument(template_doc, baseline_name, release_id, configuration)
    else:
        email_doc = CTPEmailDocument(template_doc, baseline_name, release_id, configuration)

        # Attach the patch difference to the email
        attachment_path = "{}.patch".format(baseline_name)
        attachment_path = os.path.join(email_doc.baseline_dir, attachment_path)
        if not os.path.exists(attachment_path):
            print("Patch file cannot be found: {}".format(attachment_path))
            attachment_path = None

    email_doc.create_document(build_notes, build_log_url, build_files_url)
    filename_path = email_doc.save_template(DOCDIR)

    # Now send the email.
    header("GENERATING EMAIL")
    build_user = util.email_defaults['build_user']
    build_user_email = util.email_defaults['build_user_email']
    notification = BuildNotification(build_user, build_user_email, send_to, filename_path, baseline_name, release_id, configuration, attachment_path=attachment_path)
    print(notification)
    notification.send()


if __name__ == '__main__':
    main()
