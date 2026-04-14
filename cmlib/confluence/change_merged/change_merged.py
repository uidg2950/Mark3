#!/usr/bin/python
"""
# ******************************************************************************
# *
# * (c) 2020-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:   change_merged/change_merged.py
# *
# * Description: Change Merged Class
# *
# ******************************************************************************
"""
from datetime import datetime
from json import JSONEncoder

from bson import ObjectId

from cmlib.confluence.change_merged import GERRIT_DATETIME_FORMAT
from cmlib.util.util import EMAIL_PATTERN


class ChangeMerged:
    """ Holds the Object form of the changes merged table row """

    # pylint: disable=too-many-instance-attributes
    # We're using an horizontal approach to display this attributes, avoiding
    # nested dictionaries.

    def __init__(self, attrs):
        self.base = None
        self.branch = None
        self.change_url = None
        self.committer = None
        self.date = None
        self.project = None
        self.subject = None
        self.uploader = None
        self.change_number = None
        self.patchset_number = None
        self.ticket_id = None
        self.patchset_revision = None

        for key, value in attrs.items():
            if key == 'date':
                if isinstance(value, str):  # This applies when coming from the gerrit/jenkins hook.
                    value = datetime.strptime(value, GERRIT_DATETIME_FORMAT)
            elif value and not(isinstance(value, ObjectId)) and EMAIL_PATTERN.match(value):
                value = value.split('@')[0]

            setattr(self, key, value)

    def __eq__(self, other):
        """ Defines if an object is equal to the other """
        return self.patchset_revision == other.patchset_revision

    def __str__(self):
        """compute the "informal" string representation of an object.

        :return: str
        """
        header = '---{0}:\n'.format(self.__class__)
        string = [None if att.startswith('_') else att for att in dir(self)]
        string = sorted(filter(None, string), key=len)
        string = ['{0}: {1}'.format(att, getattr(self, att)) for att in string]

        return header + '\n'.join(string) + '\n'


class ChangeMergedEncoder(JSONEncoder):
    """ Serialized for ChangeMerged """
    def default(self, o):
        if isinstance(o, datetime):
            return o.strftime(GERRIT_DATETIME_FORMAT)
        return o.__dict__
