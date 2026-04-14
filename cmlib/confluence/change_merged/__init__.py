#!/usr/bin/python
"""
# ******************************************************************************
# *
# * (c) 2020 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:   change_merged/__init__.py
# *
# * Description:    Tracks changes in Confluence by a Gerrit hook
# *
# ******************************************************************************
"""
HEADER = """<tr>
            <th>Date</th>
            <th>Baseline</th>
            <th>Project/Branch</th>
            <th>Change</th>
            <th>Committer/Uploader</th>
            <th>Subject</th>
        </tr>
    """

ROW_TEMPLATE = """
    <tr>
        <td>{date}</td>
        <td><span style="white-space: nowrap;"><b>{base}</b></span></td>
        <td><span style="white-space: nowrap;">{project}<br />{branch}</span></td>
        <td><a href="{change_url}">{change_number}</a></td>
        <td>C:{committer}<br />U:{uploader}</td>
        <td>
            <div class="content-wrapper">
              <p>{subject}</p>
              <p>
                <ac:structured-macro ac:name="jira" ac:schema-version="1" ac:macro-id="9e85136f-d260-4eb8-9757-3e7f4977ec40"><ac:parameter ac:name="columns">key,summary,type,created,updated,due,assignee,reporter,priority,status,resolution</ac:parameter><ac:parameter ac:name="serverId">{server_id}</ac:parameter><ac:parameter ac:name="key">{ticket_id}</ac:parameter></ac:structured-macro>
              </p>
            </div>
        </td>
    </tr>
"""

LINE_ENDING = '\r\n'


GERRIT_DATETIME_FORMAT = '%m/%d/%y %H:%M:%S'
