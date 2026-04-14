#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2020 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     email/util.py
# *
# * Description:
# *
# *****************************************************************************
"""
import os
import re
from email.utils import make_msgid


def map_images(text):
    """ Based on an html document as a string identify all images referenced as <img> """
    return_value = dict()
    images = re.findall(r'<img .+?/?>', text)
    for image in images:
        match = re.search('src="([^"]+?)"', image)
        path = match.group(1)
        key = os.path.basename(path)
        if key not in return_value:
            cid = make_msgid()
            # peel the <> off the cid for use in the html
            return_value.update({key: {'cid': cid[1:-1], 'path': path}})
        else:
            print('Already cached: ', key)

    return return_value
