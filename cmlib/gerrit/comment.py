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

class Comment:

    def __str__(self):
        """compute the "informal" string representation of an object.

        :return: str
        """
        header = '---{0}:\n'.format(self.__class__)
        string = [None if att.startswith('_') else att for att in dir(self)]
        string = sorted(filter(None, string), key=lambda attr: len(attr))
        string = ['{0}: {1}'.format(att, getattr(self, att)) for att in string]

        return header + '\n'.join(string) + '\n'

class CommentInput(Comment):
    '''

    '''

    def __init__(self) :
        '''

        :param attrs:
        :return:
        '''
        self.id = None
        self.path = None
        self.side = None
        self.line = None
        self.range = None
        self.in_reply_to = None
        self.updated = None
        self.message = None
        self.tag = None

        # for key, value in attrs.items():
        #     setattr(self, key, value)

class RobotCommentInfo(Comment):

    def __init__(self):
        self.robot_id = None
        self.robot_run_id = None
        self.url = None
        self.properties = None
