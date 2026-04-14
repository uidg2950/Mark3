#!/usr/bin/python
# *****************************************************************************
# *
# *  (c) 2016 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:
# *
# *   Revision History:
# *
# *****************************************************************************
from cmlib.gerrit.author import Author
from cmlib.gerrit.file import File


class CurrentPatchSet:
    '''

    '''
    def __init__(self, attrs):
        '''

        :param attrs:
        '''
        self.author = None
        self.uploader = None
        self.parents = []
        self.files = []

        for key, value in attrs.items():
            if key == 'author':
                self.author = Author(value)
            elif key == 'uploader':
                self.uploader = Author(value)
            elif key == 'files':
                for file in value:
                    self.files.append(File(file))
            else:
                setattr(self, key, value)
