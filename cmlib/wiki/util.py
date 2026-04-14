#!/usr/bin/python
# *****************************************************************************
# *
# * (c) 2016 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:
# *
# *
# * Description:
# *
# *****************************************************************************

from cmlib.wiki.edit import Edit
from cmlib.wiki.token import Token
from cmlib.wiki.query import Query


def from_json(json_object):
    '''

    :param json_object:
    :return:
    '''
    if 'login' in json_object:
        return Token(json_object['login'])
    if 'query' in json_object:
        return Query(json_object['query'])
    if 'edit' in json_object:
        return Edit(json_object['query'])
    return json_object