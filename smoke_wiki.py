#!/usr/bin/python
# *****************************************************************************
# *
# * (c) 2016 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename: smoke_wiki.py
# *
# * Description: Smoke test to communicate with wikimedia
# *
# *****************************************************************************
from cmlib.util import util
from cmlib.wiki.wikimedia import WikiMediaAPI

util.header2('Testing WIKI connection')
with WikiMediaAPI() as wikimedia:
    pass
