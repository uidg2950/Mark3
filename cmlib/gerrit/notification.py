#!/usr/bin/python
# *****************************************************************************
# *
# *  (c) 2016 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename:      notification.py
# *
# *  Description:   This file contains gerrit email notification class
# *
# *  Revision History:
# *
# *  CQ#    Author           Date          Description of Change(s)
# *  -----  -------------    ----------    ------------------------------------
# *         J. De la Fuente  01/19/2017    init version
# *****************************************************************************

from cmlib.notification.notify import Notification
from cmlib.util import sanitize

end_line = '\r\n'

class GerritNotification(Notification):
    """docstring for ReportNotification"""

    def __init__(self, sender_name, sender_email, send_to, filename, aSubject, attachment_path, server=None, aDomain=None, aEncoding=None):
        super(GerritNotification, self).__init__(sender_name, sender_email, send_to, filename, attachment_path, server, aDomain, aEncoding)
        self._subject = sanitize.sanitizeString(aSubject)
