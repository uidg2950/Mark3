#!/usr/bin/python
# ******************************************************************************
# *
# *   (c) 2013-2015 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.-
# *
# *   Filename:
# *
# *   Description:
# *
# *
# *   Revision History:
# *
# *   CQ#    Author           Date          Description of Change(s)
# *   -----  -------------    ----------    ------------------------------------
# *          A. Quintero      02/25/2015    init version
# ******************************************************************************
from cmlib.documents.document import Document
from cmlib.synergy.structures import synergy_change

class AttachmentDocument(Document):
    """
        DOCSTRING
    """
    header_insertion_point = '<!-- CM_HEADER_INSERT_POINT -->'

    def __init__(self, aFileTemplate, aDb_id, aSynergy_host, user_name:dict, test_as_solved=False):

        title = 'Attachment report'
        title += '[test_as_solved]' if test_as_solved else ''

        if isinstance(aDb_id, list):
            self.iDb_id = ''.join(str(db) + '<br />' for db in aDb_id)
        else:
            self.iDb_id = aDb_id

        if isinstance(aSynergy_host, list):
            self.iSynergy_host = ''.join(str(host) + '<br />' for host in aSynergy_host)
        else:
            self.iSynergy_host = aSynergy_host

        self.iUser_Name = user_name
        self.test_as_solved = test_as_solved
        self.is_odd = False

        Document.__init__(self, aFileTemplate, aTitle=title)
        self.add_disclaimer()
        self.add_head()

    def add_head(self):
        head_txt = r"""
            <br/>
            <div id="header" style="width: 90%; color: white ;background-color: #4676B1 ;border: 1px solid gray;">
                <h2>Attachments of {name} per CR {test}</h2>
            </div>

            <br />

            <!--
            <div style="width: 90%; padding-top: 10px">
                <div style="float: right">
                    <p>DB_ID: {db_id}</p>
                    <p>HOST:  {host}</p>
                </div>
            </div>
            -->
            <br/>
        """

        # TODO: get the values from the dictionary
        test_as_solved = '[test_as_solved]' if self.test_as_solved else ''
        head_txt = head_txt.format(db_id=self.iDb_id,host=self.iSynergy_host,test=test_as_solved, name=self.iUser_Name)
        self.insert_text(self.header_insertion_point, head_txt)

    def switch_odd(self) -> str:
        is_odd = "odd" if self.is_odd else ""
        self.is_odd = not self.is_odd
        return is_odd

    def get_row_txt(self, change_request: synergy_change) -> str:
        """

        :param change_request
        :return:
        """
        is_odd = self.switch_odd()
        user_name = self.iUser_Name
        test_date = change_request.get_test_date()
        change_id = change_request.get_display()
        change_status = change_request.get_status()
        attachment_list = change_request.get_attachment()
        platform_module_name = change_request.get_platform_module_name()

        li_element = '<li>{}</li>'

        attachment_marked = []
        for attachment in attachment_list:
            if 'test' in attachment:
                attachment = '<font color="red">{}</font>'.format(attachment)
            attachment_marked.append(attachment)

        attachment = '\n'.join([li_element.format(attach) for attach in attachment_marked])

        row = r"""
            <tr class="{odd}">
                <td>{platform_module_name}</td>
                <td>{change_id}</td>
                <td>{change_status}</td>
                <td>{test_date}</td>
                <td>
                    <ol>
                        {attachment}
                    </ol>
                </td>
            </tr>
        """
        row = row.format(change_id=change_id, user_name=user_name,
                         platform_module_name=platform_module_name,
                         attachment=attachment, test_date=test_date,
                         change_status=change_status, odd=is_odd)
        return row

    def insert_table(self, multiple_rows):
        html_to_insert = r'''
        <table style="width: 90%">
            <thead>
                <tr>
                    <th class="50px">MODULE</th>
                    <th class="50pxx">CR</th>
                    <th class="50pxx">STATUS</th>
                    <th class="75px">TEST DATE</th>
                    <th class="200px">ATTACHMENTS</th>
                </tr>
            </thead>
            <tbody>
                {rows}
            </tbody>
        </table>
        <br/>'''

        rows = ''.join(row for row in multiple_rows)
        html_to_insert = html_to_insert.format(rows=rows)

        self.insert_text(self.table_insert_point, html_to_insert)