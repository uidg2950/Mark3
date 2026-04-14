#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2016-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     confluence/__init__.py
# *
# * Description:  Module variables for Confluence related tasks
# *
# *****************************************************************************
"""
from cmlib.confluence.attachment import Attachment, Metadata, AttachmentExtensions
from cmlib.confluence.body import Body, Storage
from cmlib.confluence.children_map import ChildrenMap
from cmlib.confluence.generic import Extensions
from cmlib.confluence.history import History
from cmlib.confluence.page import Page, Comment
from cmlib.confluence.results import Results
from cmlib.confluence.space import Space
from cmlib.confluence.user import User, ProfilePicture
from cmlib.confluence.version import Version

CONFLUENCE_HOST = 'central.confluence.automotive.cloud'
CONFLUENCE_SPACE_DEFAULT = "TP"
CONFLUENCE_PORT = '443'
CONFLUENCE_URL = 'https://{}:{}'.format(CONFLUENCE_HOST, CONFLUENCE_PORT)
CONFLUENCE_CONTENT_API_URL = '{}/rest/api/content'.format(CONFLUENCE_URL)
CONFLUENCE_USER_API_URL = '{}/rest/api/user'.format(CONFLUENCE_URL)
CONFLUENCE_API_SEARCH_URL = '{}/search'.format(CONFLUENCE_CONTENT_API_URL)

# Pages of interest
COMMIT_LOG_FORMAT_URL = CONFLUENCE_URL + '/display/SWPT/Commit+Log+Format'
COPYRIGHTS_URL = CONFLUENCE_URL + '/display/TP/Copyrights'
UNTRACKED_FILES_URL = CONFLUENCE_URL + '/x/DItCU'
KLOCWORK_INSTRUCTIONS_URL = CONFLUENCE_URL + '/x/pbItU'


def from_json(json_entry):
    """

    :param json_entry: json representation of the CQL response
    :return: A casted Confluence object if a match happens, otherwise the same entry
    """
    if "results" in json_entry and "start" in json_entry and "limit" in json_entry and "size" in json_entry:
        return_value = Results(json_entry)
    elif "id" in json_entry and "type" in json_entry and "status" in json_entry and "title" in json_entry:
        # and "extensions" in confluence_object and "space" in confluence_object and "history" in confluence_object
        confluence_type = json_entry["type"]
        if confluence_type == 'page':
            return_value = Page(json_entry)
        elif confluence_type == 'attachment':
            return_value = Attachment(json_entry)
        elif confluence_type == 'comment':
            return_value = Comment(json_entry)
        else:
            print("Unknown classification for {} type".format(confluence_type))
    elif "id" in json_entry and "key" in json_entry and "name" in json_entry and "type" in json_entry:
        return_value = Space(json_entry)
    elif "latest" in json_entry and "createdBy" in json_entry and "createdDate" in json_entry:
        return_value = History(json_entry)
    elif "by" in json_entry and "when" in json_entry:
        return_value = Version(json_entry)
    elif "type" in json_entry and "username" in json_entry and "userKey" in json_entry and "profilePicture" in json_entry and "displayName" in json_entry:
        return_value = User(json_entry)
    elif "path" in json_entry and "width" in json_entry and "height" in json_entry and "isDefault" in json_entry:
        return_value = ProfilePicture(json_entry)
    elif "storage" in json_entry:
        return_value = Body(json_entry)
    elif "value" in json_entry and "representation" in json_entry:
        return_value = Storage(json_entry)
    elif "mediaType" in json_entry and "labels" in json_entry:
        return_value = Metadata(json_entry)
    elif "mediaType" in json_entry and "fileSize" in json_entry:
        return_value = AttachmentExtensions(json_entry)
    elif "position" in json_entry:
        return_value = Extensions(json_entry)
    elif "page" in json_entry and "_links" in json_entry and "_expandable" in json_entry:
        return_value = ChildrenMap(json_entry)
    else:
        return_value = json_entry

    return return_value


class ConfluenceAlreadyExistException(Exception):
    """ Stub send when we the query for a page already contains a result """


class ConfluencePageNotFound(Exception):
    """ Stub send when we the query for a page could not be found after """


class PageNotFoundException(Exception):
    """ Stub send when we are not capable to locate a Confluence resource """


class ParentParadoxException(Exception):
    """ Stub sent when the page is its own parent """
