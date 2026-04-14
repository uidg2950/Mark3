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


class Project:
    '''

    '''
    def __init__(self, name=None, revision=None):
        '''

        :return:
        '''
        self.name = name if name else ''
        self.path = None
        self.revision = revision if revision else 'master' # default manifest
        self.upstream = None
        self.groups = None

    @property
    def branch(self):
        """

        :return:
        """
        return self.upstream if self.upstream else self.revision

    def __lt__(self, other):
        '''

        :param other:
        :return:
        '''
        return len(self.name) < len(other.name)

    def __le__(self, other):
        '''

        :param other:
        :return:
        '''
        return len(self.name) <= len(other.name)

    def __eq__(self, other):
        '''

        :param other:
        :return:
        '''
        return len(self.name) == len(other.name)

    def __ne__(self, other):
        '''

        :param other:
        :return:
        '''
        return len(self.name) != len(other.name)

    def __gt__(self, other):
        '''

        :param other:
        :return:
        '''
        return len(self.name) > len(other.name)

    def __ge__(self, other):
        '''

        :param other:
        :return:
        '''
        return len(self.name) >= len(other.name)

    def __str__(self):
        """compute the "informal" string representation of an object.

        :return: str
        """
        header = '---{0}:\n'.format(self.__class__)
        string = [None if att.startswith('_') else att for att in dir(self)]
        string = sorted(filter(None, string), key=lambda attr: len(attr))
        string = ['{0}: {1}'.format(att, getattr(self, att)) for att in string]

        return header + '\n'.join(string) + '\n'