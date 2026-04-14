#!/usr/bin/python
# ******************************************************************************
# *
# *   (c) 2013-2017 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:     weekly_tracker_report.py
# *   This script needs xlsxwriter installed with:  pip3 install xlsxwriter
# *****************************************************************************

import xlsxwriter
from cmlib.util import shared_drive

class TrackerReport:

    def __init__(self, data):
        self.data = data

    def add_header(self):
        #Header list with title and column width
        headers_list = (['Ticket ID', 15], ['Synopsis', 35], ['Type', 7], ['Severity', 15], ['Package', 40],
                        ['Branch', 25], ['URL Gerrit', 50], ['Owner', 15], ['Merge Day', 15],
                        ['Release/Dev Line', 25], ['Need to alert MOL/stability PDs?', 40],
                        ['Need to merge to other branches', 40], ['API Change?', 15])

        format_style = self.workbook.add_format({'bold': True, 'border': True})


        col = 0
        for header, width in headers_list:
            self.worksheet.set_column(col, col, width)
            self.worksheet.write(0, col, header, format_style)
            col += 1

    def add_data(self):
        cell_format = self.workbook.add_format({'border': True, 'text_wrap': True})
        date_format = self.workbook.add_format({'border': True, 'num_format': 'mm/dd/yyyy'})

        for row, ticket_name in enumerate(self.data):
            row_data = self.data[ticket_name]
            self.worksheet.set_row(row + 1, 60)

            for column, cell in enumerate(row_data):
                if column != 8:
                    self.worksheet.write_string(row + 1, column, cell, cell_format)
                else:
                    self.worksheet.write_datetime(row + 1, column, cell, date_format)

    def create_report(self, output_file):
        self.workbook = xlsxwriter.Workbook(output_file)
        self.worksheet = self.workbook.add_worksheet()
        self.worksheet.hide_gridlines(2)
        self.add_header()
        self.add_data()
        self.worksheet.autofilter('A1:M' + str(len(self.data) + 1))
        self.workbook.close()
        publish_location = output_file.replace('/', '\\')
        publish_location = publish_location.replace(r'\u01\app\jenkins', r'\\{}'.format(shared_drive))
        print("Document saved to: {0}".format(publish_location))
