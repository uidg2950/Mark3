#!/usr/bin/python
"""
# *****************************************************************************
# *
# *  (c) 2021 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename: django/__init__.py
# *
# *****************************************************************************
"""
from urllib.parse import urljoin
from cmlib.util.util import rest_api_server

DJANGO_SERVER = "http://{}:8000/".format(rest_api_server)
BULK_PROJECTS_DB_URL = urljoin(DJANGO_SERVER, 'api/bulk_projects/')
RELEASE_PLAN_DB_URL = urljoin(DJANGO_SERVER, 'api/baselineplan')
REVISIONS_DB_URL = urljoin(DJANGO_SERVER, 'api/revisions/')
