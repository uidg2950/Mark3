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


class Report() :
    '''

    '''

    def __init__(self, manifests_dic):
        '''

        :param manifests_dic:
        :return:
        '''

        self.rows = []
        self.columns = []

        for branch, manifest in manifests_dic.items():
            for name, project in manifest.projects.items():
                if name not in self.rows:
                    self.rows.append(name)
            self.columns.append(branch)

        self.rows = sorted(self.rows)
        self.columns = sorted(self.columns, key=lambda c: (len(c), c))
        self.data = manifests_dic

    def __str__(self):
        '''

        :return:
        '''
        result = ''
        maxRowName = 0
        maxColName = 0
        for r in self.rows :
            maxRowName = max(len(str(r)), maxRowName)
        header = ' ' * maxRowName

        for c in self.columns :
            maxColName = max(len(str(c)), maxColName)

        for c in self.columns :

            left_padding = right_padding = ' ' * int((maxColName - len(c))/2)
            total_len = len(left_padding) + len(right_padding) +  len(c)
            left_padding += ' ' if total_len != maxColName else ''
            header += ('|' + left_padding + '%s' + right_padding) % str(c)

        result += header + '\n'
        for x in range(len(self.rows)):
            project = self.rows[x]
            rHead = ('%-' + str(maxRowName) + 's') % str(self.rows[x])
            for y in range(len(self.columns)):
                branch = self.columns[y]
                try:
                    revision = self.data[branch].projects[project].revision[:maxColName]
                except KeyError:
                    revision = ' '
                left_padding = right_padding = ' ' * int((maxColName - len(revision)) / 2)
                final_len = len(left_padding) + len(right_padding)  +  len(revision)
                left_padding += ' ' if final_len != maxColName else ''
                revision = (left_padding + '%s' + right_padding) % str(revision)
                rHead += ('%' + str(len(branch)) + 's') % str('|' + revision)
            result += rHead + '\n'
        return result