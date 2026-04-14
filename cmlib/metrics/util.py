#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2016-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     util.py
# *
# * Description:
# *
# *****************************************************************************
"""
import os
from datetime import datetime
from cmlib.util.sanitize import sanitizeString
from cmlib.util.request import http_request

KPI_API_URL = "http://dpvx024x.qh.us.int.automotive-wan.com:4000/api/"


def push_kpi_data(data, endpoint):
    """Main function to push data to the kpis database

    :param data: dictionary with the kpis data
    :param endpoint: endpoint for the post request (build, bew, loc, ram...)
    :return None
    """
    # Get build id from environment
    build_id = sanitizeString(os.environ['BASELINE_NAME'])
    data['build_id'] = build_id

    if 'PUSH_RESULTS' in os.environ and os.environ['PUSH_RESULTS'].lower() == "true":
        check_base_info(build_id)
        url = "{}{}".format(KPI_API_URL, endpoint)
        http_request(url, "POST", json=data)


def check_base_info(build_id):
    """
    Check if the base info of the build is already in the database

    @param build_id:
    @return:
    """
    url = "{}{}".format(KPI_API_URL, 'build')
    query = {"build_id": build_id}
    response = http_request(url, "GET", params=query)
    # If build info not in the database, generate dictionary and update the db
    if response and response.json()['count'] == 0:
        base_info = {
            "build_id": build_id,
            "release_id": os.getenv("RELEASE_ID"),
            "baseline_version": os.getenv("bld_version_number"),
            "job_name": os.getenv("JOB_BASE_NAME"),
            "build_date": datetime.today().strftime('%Y-%m-%d'),
            "jenkins_url": os.getenv("BUILD_URL"),
            "status": os.getenv("BUILD_EXIT_CODE")
        }

        http_request(url, "POST", json=base_info)
        print("{} added to the builds database".format(base_info))
