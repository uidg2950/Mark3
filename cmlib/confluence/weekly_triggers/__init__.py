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
# * Filename:   weekly_triggers/__init__.py
# *
# * Description:    Tracks changes in Confluence by a Gerrit hook
# *
# ******************************************************************************
"""
PAGE_TEMPLATE = """<div style="width: 100.0%;padding-top: 10.0px;">
            {style}

            {notice}

            <table>
                <thead>
                  <tr>
                    {th_rows}
                  </tr>
                </thead>
                <tbody>
                    {td_rows}
                </tbody>
            </table>
        </div>"""

NOTICE = """<div style="width: 100.0%;">
  <p class="auto-cursor-target">
    <br/>
  </p>
  <ac:structured-macro ac:macro-id="5d45242a-c495-4b7e-8cc1-94cd79d4fe33" ac:name="info" ac:schema-version="1">
    <ac:parameter ac:name="title">CRON</ac:parameter>
    <ac:rich-text-body>
      <p>This field follows the syntax of cron (with minor differences).</p>
      <p>Specifically, each line consists of 5 fields separated by TAB or whitespace:</p>
      <p>
        <strong>      MINUTE HOUR DOM MONTH DOW</strong>
      </p>
      <p/>
      <ul>
        <li>MINUTE within the hour (0–59)</li>
        <li>HOUR The hour of the day (0–23)</li>
        <li>DOM The day of the month (1–31)</li>
        <li>MONTH The month (1–12)</li>
        <li>DOW The day of the week (0–7) where 0 and 7 are Sunday.</li>
      </ul>
    </ac:rich-text-body>
  </ac:structured-macro>
</div>"""