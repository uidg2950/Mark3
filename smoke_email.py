#!/usr/bin/python
"""
# ******************************************************************************
# *
# * (c) 2020 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename: smoke_email.py
# *
# * Description: Send dummy emails for html and txt
# *
# ******************************************************************************
"""
import getpass
import sys
from datetime import datetime
from socket import gethostname

from cmlib.notification.notify import Notification
from cmlib.util.util import email_defaults


def main():
    """ Entry point """
    sent_to = sys.argv[1]

    from_name = email_defaults['build_user']
    from_email = email_defaults['build_user_email']
    username = getpass.getuser()
    hostname = gethostname()

    # TXT files
    filename = 'dummy.txt'
    with open(filename, 'w') as file:
        file.write('Hello ' + username + ' From ' + hostname + ' At ' + str(datetime.now()))

    notification = Notification(from_name, from_email, sent_to, filename)
    notification.send()

    # HTML example
    filename = 'dummy.html'
    with open(filename, 'w') as file:
        file.write("""<!DOCTYPE html>
<html>
<body>
<h1>Hello {user}</h1>
<p>From {host}</p> <p>At {timestamp}</p>
</body>
</html>""".format(user=username, host=hostname, timestamp=str(datetime.now())))

    notification = Notification(from_name, from_email, sent_to, filename)
    notification.send()


if __name__ == '__main__':  # pragma: no cover
    main()
