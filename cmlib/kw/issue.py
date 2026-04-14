#!/usr/bin/python
"""
# ******************************************************************************
# *
# * (c) 2013-2020 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename: issue.py
# *
# * Description: Representation for a KW issue
# *
# ******************************************************************************
"""
import time
import os.path


class Issue:
    """ Representation for a KW issue """

    def __init__(self, attrs):
        self._id = attrs["id"]
        self._message = attrs["message"]
        self._file = attrs["file"]
        self._method = attrs["method"]
        self._code = attrs["code"]
        self._severity = attrs["severity"]
        self._severityCode = attrs["severityCode"]
        self._state = attrs["state"]
        self._status = attrs["status"]
        self._taxonomyName = attrs["taxonomyName"]
        self._url = attrs["url"]
        self._created = time.ctime(attrs["dateOriginated"] / 1000)

    def __str__(self):
        return_value = ""
        return_value += "{0} | ".format(self._id)
        return_value += "{0} | ".format(os.path.split(self._file)[-1])
        return_value += "{0} | ".format(self._method)
        return_value += "{0} | ".format(self._code)
        return_value += "{0} | ".format(self._severity)
        return_value += "{0} | ".format(self._severityCode)
        return_value += "{0} | ".format(self._state)
        return_value += "{0} | ".format(self._status)
        return_value += "{0} | ".format(self._taxonomyName)
        return_value += "{0} | ".format(self._message)
        return_value += "{0} | ".format(self._url)
        return_value += "{0}".format(self._created)
        return return_value

    @property
    def severity(self):
        """ Getter for self._severity """
        return self._severity

    @severity.setter
    def severity(self, value):
        self._severity = value

    @property
    def id(self):
        return self._id

    @id.setter
    def id(self, value):
        self._id = value

    @property
    def url(self):
        """ Getter for self._url """
        return self._url

    @property
    def state(self):
        return self._state
