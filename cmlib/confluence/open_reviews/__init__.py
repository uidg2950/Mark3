"""
# ******************************************************************************
# *
# *   (c) 2020 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:     open_reviews/open_reviews.py
# *
# *   Description:  This python file generates a single web page table
# *                 with the changes in synergy baselines compared
# *
# *   Revision History:
# *
# *****************************************************************************
"""
HTML_TABLE_TEMPLATE = """{style}

        <table>
        <p class="auto-cursor-target" style="text-align: center;">
  <ac:image ac:height="400">
    <ri:attachment ri:filename="{filename}"/>
  </ac:image>
</p>
    <tbody>{header}
        {rows}
        </tbody></table>"""

HEADER = """
    <tr>
        <th>Release</th>
        <th>Project</th>
        <th>Branch</th>
        <th>Owner</th>
        <th>URL</th>
        <th>Subject</th>
        <th>Last Update</th>
        <th>Days since update</th>
    </tr>
"""

ROW = """
    <tr>
        <td>{release}</td>
        <td>{project}</td>
        <td>{branch}</td>
        <td>{owner}</td>
        <td><a href="{gerrit_url}/{number}">{number}</a></td>
        <td>{subject}</td>
        <td>{last_update}</td>
        <td>{days_since_update}</td>
    </tr>
"""