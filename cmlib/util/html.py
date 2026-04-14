#!/usr/bin/python
"""
# *****************************************************************************
# *
# *  (c) 2022 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename: util/html.py
# *
# *   Description: HTML Utilities
# *
# *****************************************************************************
"""

def get_ul_from_list(a_list):
    """
    @param a_list: list list of elements to be converted to an unordered list.
    :return: str
    creats html code for unoredered list from list provided
    """
    if a_list and isinstance(a_list, list):
        ulist = '\n'.join('<li>{}</li>'.format(_) for _ in a_list)
    else:
        ulist = ''
    ulist = '<ul>' + ulist + '</ul>'
    return ulist

def generate_hyperlink(link, title=None):
    """
    @param link: str link to be generated
    @param title: str text that will appear for the hyperlink
    :return: str
    creates html code for hyperlink. If no title specified, then the same
    hyperlink text will be displayed
    """
    if not title:
        title = link
    link = "<a href=\"{link}\">{title}</a>".format(link=link, title=title)
    return link
