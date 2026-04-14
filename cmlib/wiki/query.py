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

class Query():
    '''

    '''

    def __init__(self, attrs):
        '''

        :param attrs:
        :return:
        '''
        for key, value in attrs.items():
            setattr(self, key, value)

        # Hopefully there's only one page id per query
        for page, value in self.pages.items():
            for k, v in value.items():
                setattr(self, k, v)
