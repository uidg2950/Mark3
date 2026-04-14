#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2016-2020 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     git_mdm_sync_report_generator.py
# *
# * Description:
# *
# *****************************************************************************
"""
import os
import sys
import datetime

from cmlib.util import util
from cmlib.notification.notify import ReportNotification

try:
    DOCDIR = os.environ['DOCDIR']
except KeyError:
    raise BaseException("ERROR: environment not set")


def main():
    """ Entry Point """
    # Command-Line arguments
    send_to = sys.argv[1]

    # Global Variables
    sync_dir = os.path.join(DOCDIR, 'mdm_sync')

    # Main execution
    util.header("Generating document")
    report_path = os.path.join(sync_dir, 'mdm_sync_report.txt')
    with open(report_path, 'w', encoding='ascii') as outfile:
        # Iterate through all files
        walk_dir = os.path.realpath(sync_dir)
        for root, _, files in os.walk(walk_dir):
            for filename in files:
                file_path = os.path.join(root, filename)
                if os.stat(file_path).st_size:
                    print('Update contents available for {}'.format(file_path))
                    with open(file_path, 'r') as sync_file:
                        outfile.writelines(sync_file.readlines())
                else:
                    print('No contents available for {}'.format(file_path))

    if os.stat(report_path).st_size:
        util.header("Generating email")
        user_name = util.email_defaults['build_user']
        user_email = util.email_defaults['build_user_email']

        subject = "MDM_SYNC report - {}".format(datetime.date.today())
        notification = ReportNotification(user_name, user_email, send_to, report_path, subject)
        print(notification)
        notification.send()
    else:
        print('No updates area available')


if __name__ == '__main__':
    main()
