#!/usr/bin/python
"""
# ******************************************************************************
# *
# * (c) 2013-2020 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename: confluence_test.py
# *
# * Description:
# *
# ******************************************************************************
"""
import os
from datetime import datetime

from cmlib.confluence.query import Query as Confluence_Query
from cmlib.confluence import CONFLUENCE_URL
from cmlib.util import util

# Global variables
timestamp_verbose = datetime.now().strftime("%c")

# Main execution

#
# Confluence connection
#
util.header2('Downloading attachment')
CONFLUENCE_PAGE = 'Dummy'
query = Confluence_Query()
pages = query.search(limit=25, title=CONFLUENCE_PAGE, content='page')
for page in pages.results:
    page_id = page.id
    query_version = query.read_content(page_id=page_id, expand='version.number')
    attachment_query = query.get_attachment_url(page_id=page_id)

for attachment in attachment_query.results:
    attachment_id = attachment.id
    download_url = CONFLUENCE_URL + attachment.links['download']
    content = query.send_get(url=download_url)
    content = content.splitlines()
    content.extend([timestamp_verbose])

    byte_content = str.encode('\n'.join(content))
    form_data = {
        'file': byte_content,   # We need to send bytes
        'comment': timestamp_verbose,
        'minorEdit': "true",
    }
    response = query.update_attachment(page_id=page_id, attachment_id=attachment_id, multipart_form_data=form_data)
    print(response)
