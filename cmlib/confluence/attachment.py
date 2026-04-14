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
# * Filename:    attachment.py
# *
# * Description: Class for Confluence Attachments
# *
# ******************************************************************************
"""
from cmlib.confluence.generic import Generic


class Attachment(Generic):
    def __init__(self, attrs):
        self.id = None
        self.type = None
        self.status = None
        self.title = None
        self._links = None

        Generic.__init__(self, attrs)

    @property
    def links(self):
        """ Getter for self._links """

        return self._links


class Metadata:
    """ """

    def __init__(self, attrs):
        self.mediaType = None
        self.labels = None
        Generic.__init__(self, attrs)


class AttachmentExtensions:
    """ """

    def __init__(self, attrs):
        self.mediaType = None
        self.fileSize = None
        Generic.__init__(self, attrs)
