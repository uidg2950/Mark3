#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2018-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:    jenkins_job_finder.py
# *
# * Description:  This python file search for a jenkins JOB_NAME
# *               given its jenkins JOB_BASE_NAME and gives the option to append
# *               found item to the <STARTER_JOB_NAME>.properties file.
# *               Nomenclature for appended items (one per line):
# *               JOB_BASE_NAME=JOB_NAME
# *
# ****************************************************************************
"""
import sys
from cmlib.util import util
from cmlib.jenkins.query import JenkinsAPI


def main():
    """ Entry point """
    # command line arguments
    # jenkins JOB_BASE_NAME to search its JOB_NAME from full URL
    job_base_name = sys.argv[1]  # Ex: HTP-APP-MDM9X28-2Y-BUILD
    update_properties = sys.argv[2]  # Boolean -> to write found item to .properties file
    write_output = sys.argv[3] if len(sys.argv) > 3 else 'false'  # Boolean -> optional arg

    # verdict default value
    verdict = "false"

    # Sanitize inputs
    update_properties = update_properties.upper() == 'TRUE'
    write_output = write_output.upper() == 'TRUE'

    util.header3('Looking for JOB_BASE_NAME: {}'.format(job_base_name))
    with JenkinsAPI(job_base_name=job_base_name) as jenkins_query:
        job_name = jenkins_query.get_job_full_url(job_base_name)
        if job_name:
            job_name = '/'.join([s.strip('/') for s in job_name.split('job')[1:]])
            verdict = 'true'
            print('JOB_NAME found: {}'.format(job_name))
            if update_properties:
                properties_text = '{}={}\n'.format(job_base_name, job_name)
                properties_filename = '{}.properties'.format(job_base_name)
                util.text_to_file(properties_filename, properties_text)
        else:
            print('JOB_NAME: {} not found'.format(job_base_name))

    if write_output:
        util.text_to_file(job_base_name, "{}\n".format(verdict))


if __name__ == '__main__':
    main()
