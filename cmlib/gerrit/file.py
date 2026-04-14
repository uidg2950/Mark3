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
class File:
    '''

    '''
    def __init__(self, attrs):
        '''

        :param attrs:
        '''
        self.file = None
        self.deletions = None
        self.insertions = None
        self.type = None

        for key, value in attrs.items():
            setattr(self, key, value)

    def __str__(self):
        return '{}:\t {}'.format(self.type, self.file)