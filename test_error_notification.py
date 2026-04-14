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
# * Filename:     test_error_notification.py
# *
# * Description:  efs notifications for
# *
# *****************************************************************************
"""
import sys

from cmlib.util import util
from cmlib.notification.notify import ReportNotification


def main():
    """ Entry point """
    release_id = sys.argv[1]
    baseline = sys.argv[2]
    build_log_url = sys.argv[3]
    domain = sys.argv[4]
    test_type = sys.argv[5]
    send_to = sys.argv[6]

    build_log_url = "{}console".format(build_log_url)

    util.header("Generating document")
    text = """There was an error with the test stage of: {}. Please check the logs.
            """.format(build_log_url)

    report_path = "report.txt"
    with open(report_path, 'w') as report:
        report.write(text)

    util.header("Generating email")
    build_user = util.email_defaults['build_user']
    build_user_email = util.email_defaults['build_user_email']

    subject = "{release} - Fatal error in test stage ({domain}-{type}): {baseline}!"
    subject = subject.format(release=release_id, baseline=baseline, domain=domain, type=test_type)

    notification = ReportNotification(build_user, build_user_email, send_to, report_path, subject)
    print(notification)
    notification.send()


if __name__ == '__main__':
    main()
