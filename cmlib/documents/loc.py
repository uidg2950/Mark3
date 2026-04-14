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
# *          A. Quintero      02/26/2015    Adding sum columns
# ******************************************************************************
from cmlib.documents.document import Document


class LOCDocument(Document):
    """
        DOCSTRING
    """
    header_insertion_point = '<!-- CM_HEADER_INSERT_POINT -->'

    def __init__(self, aFileTemplate, aDb_id, aSynergy_host, aId_pairs:dict, test_as_solved=False):
        if test_as_solved:
            title = "LOC report"
        else:
            title = "LOC report [test_as_solved]"

        if isinstance(aDb_id, list):
            self.iDb_id = ''.join(str(db) + '<br />' for db in aDb_id)
        else:
            self.iDb_id = aDb_id

        if isinstance(aSynergy_host, list):
            self.iSynergy_host = ''.join(str(host) + '<br />' for host in aSynergy_host)
        else:
            self.iSynergy_host = aSynergy_host

        self.iId_pairs = aId_pairs
        self.test_as_solved = test_as_solved
        self.is_odd = False

        Document.__init__(self, aFileTemplate, aTitle=title)
        self.add_disclaimer()
        self.add_head()

    def add_head(self):
        head_txt = r"""
            <br/>
            <div id="header" style="width: 90%; color: white ;background-color: #4676B1 ;border: 1px solid gray;">
                <h2>Lines of Code modified per month {test}</h2>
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
        test_as_solved = "[test_as_solved]" if self.test_as_solved else ""
        head_txt = head_txt.format(db_id=self.iDb_id, host=self.iSynergy_host, test=test_as_solved)
        self.insert_text(self.header_insertion_point, head_txt)

    @property
    def get_totals(self):
        is_odd = "odd" if self.is_odd else ""
        user_name = "TOTAL"

        total = 0
        append_total = 0
        changed_total = 0
        deleted_total = 0

        for uid, values in self.iId_pairs.items():
            append_total += self.iId_pairs[uid]['a']
            changed_total += self.iId_pairs[uid]['c']
            deleted_total += self.iId_pairs[uid]['d']

        total += append_total + changed_total + deleted_total

        row = r"""
            <tr class="{5}">
                <td colspan="{colspan}">{0}</td>
                <td>{1}</td>
                <td>{2}</td>
                <td>{3}</td>
                <td><b>{4}</b></td>
            </tr>
        """
        row = row.format(user_name, append_total, deleted_total, changed_total, total, is_odd, colspan=self.colspan)

        return row

    def switch_odd(self) -> str:
        is_odd = "odd" if self.is_odd else ""
        self.is_odd = not self.is_odd
        return is_odd


class LOCDocumentUser(LOCDocument):

    colspan = 3

    def get_row_txt(self, uid: str) -> str:
        """

        :param uid
        :return:
        """
        is_odd = self.switch_odd()

        user_name = self.iId_pairs[uid]["name"]
        append_total = self.iId_pairs[uid]['a']
        changed_total = self.iId_pairs[uid]['c']
        deleted_total = self.iId_pairs[uid]['d']
        db_id = self.iId_pairs[uid]['db'] if self.iId_pairs[uid]['db'] else "NA"
        total = append_total + changed_total + deleted_total

        row = r"""
            <tr class="{odd}">
                <td>{db}</td>
                <td>{uid}</td>
                <td>{user_name}</td>
                <td>{append}</td>
                <td>{deleted}</td>
                <td>{changed}</td>
                <td><b>{total}</b></td>
            </tr>
        """
        row = row.format(uid=uid, user_name=user_name, append=append_total, deleted=deleted_total,
                         changed=changed_total, total=total, odd=is_odd, db=db_id)
        return row

    def insert_table(self, multiple_rows):
        html_to_insert = r"""
        <table style="width: 90%">
            <thead>
                <tr>
                    <th class="100px">DB</th>
                    <th class="100px">UID</th>
                    <th class="200px">NAME</th>
                    <th class="100px">ADDED</th>
                    <th class="100px">DELETED</th>
                    <th class="100px">CHANGED</th>
                    <th class="100px">TOTAL</th>
                </tr>
            </thead>
            <tbody>
                {rows}
            </tbody>
        </table>
        <br/>"""

        # get the totals
        multiple_rows += self.get_totals
        rows = ''.join(row for row in multiple_rows)
        html_to_insert = html_to_insert.format(rows=rows)

        self.insert_text(self.table_insert_point, html_to_insert)


class LOCDocumentDB(LOCDocument):

    colspan = 1
    def get_row_txt(self, db_id: str) -> str:
        """

        :param db_id
        :return:
        """
        is_odd = self.switch_odd()

        # db_name = self.iId_pairs[db_id]["name"]
        append_total = self.iId_pairs[db_id]['a']
        changed_total = self.iId_pairs[db_id]['c']
        deleted_total = self.iId_pairs[db_id]['d']
        total = append_total + changed_total + deleted_total

        row = r"""
            <tr class="{odd}">
                <td>{db}</td>
                <td>{append}</td>
                <td>{deleted}</td>
                <td>{changed}</td>
                <td><b>{total}</b></td>
            </tr>
        """
        row = row.format(append=append_total, deleted=deleted_total,
                         changed=changed_total, total=total, odd=is_odd, db=db_id)
        return row

    def insert_table(self, multiple_rows):
        html_to_insert = r"""
        <table style="width: 90%">
            <thead>
                <tr>
                    <th class="100px">DB</th>
                    <th class="100px">ADDED</th>
                    <th class="100px">DELETED</th>
                    <th class="100px">CHANGED</th>
                    <th class="100px">TOTAL</th>
                </tr>
            </thead>
            <tbody>
                {rows}
            </tbody>
        </table>
        <br/>"""

        # get the totals
        multiple_rows += self.get_totals
        rows = ''.join(row for row in multiple_rows)
        html_to_insert = html_to_insert.format(rows=rows)

        self.insert_text(self.table_insert_point, html_to_insert)