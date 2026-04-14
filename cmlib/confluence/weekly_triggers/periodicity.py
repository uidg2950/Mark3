#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2020-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename: periodicity.py
# *
# *
# * Description: Representation of the Jenkins Triggers for CRON
# *
# *****************************************************************************
"""
from datetime import datetime

from cmlib.confluence.weekly_triggers.util import get_url_basename, parse_cron


class JobPeriodicity:
    """  Holds the representation for a job_name + cron """

    def __init__(self, attrs):
        """" Constructor """
        self.job_url = None
        self.release_id = None
        self.periodicity = []
        self._last_executed = 0

        for key, value in attrs.items():
            setattr(self, key, value)

    @property
    def last_executed(self):
        """ Getter for last_executed """
        return self._last_executed

    @last_executed.setter
    def last_executed(self, value):
        """ Setter for last_executed

        This guarantees an int value is used
        """
        self._last_executed = int(value)

    @property
    def verbose(self):
        """ Prints the Human Readable CRON entry"""
        entries = []
        for entry in self.periodicity:
            try:
                verbose = parse_cron(entry)
            except TypeError:
                verbose = 'Error'

            entries.append(verbose)

        return entries

    def __eq__(self, other):
        """ Equals """
        return self.last_executed == other.last_executed

    def __gt__(self, other):
        """ Greater Than """
        return self.last_executed > other.last_executed

    def __lt__(self, other):
        """ Greater Than """
        return self.last_executed < other.last_executed

    def __str__(self):
        """compute the "informal" string representation of an object.

        :return: str
        """
        header = '---{0}:\n'.format(self.__class__)
        string = [None if att.startswith('_') else att for att in dir(self)]
        string = sorted(filter(None, string), key=len)
        string = ['{0}: {1}'.format(att, getattr(self, att)) for att in string]

        return header + '\n'.join(string) + '\n'


class PeriodicityTable:
    """ Holds entries for Jobs Periodicity """

    def __init__(self, jobs):
        self.jobs = jobs

        for job in jobs:
            self.columns = sorted(p for p in dir(job) if not p.startswith('_'))

    def get_headers(self):
        """ Converts the columns in <th> elements """
        style = 'style="color: white;"'
        return '\n'.join('<th {}>{}</th>'.format(style, c.replace('_', ' ')) for c in self.columns)

    def get_rows(self):
        """ Converts the entries into <td> elements """
        rows = []
        row_template = '<td {style}>{}</td>'
        row_anchor_template = '<a href="{0}">{1}</a>'
        for job in sorted(self.jobs, reverse=True):
            row = '<tr>'
            for column in self.columns:
                css = ''    # no style by default
                text = getattr(job, column, "")

                # If an http link surround with an anchor
                if column == 'color':
                    # Anime appears then the job is running and shows the previous build state
                    text = text.replace('_anime', '')
                    css = 'style="color:white; background-color: {}"'.format(text)
                elif isinstance(text, list):
                    text = '<br/>'.join(text)
                elif isinstance(text, int):
                    timestamp = datetime.fromtimestamp(text/1000)
                    text = timestamp.strftime("%c %z")
                elif text.startswith('http'):
                    base_name = get_url_basename(text)
                    text = row_anchor_template.format(text, base_name)

                row += row_template.format(text, style=css)
            row += '</tr>'
            rows.append(row)

        return '\n'.join(rows)
