#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2021 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     check_release_plan.py
# *
# * Description: Check release plan database and trigger Jenkins jobs
# *
# *****************************************************************************
"""
import os
import sys
from datetime import datetime
import requests

from cmlib.django import RELEASE_PLAN_DB_URL

def main():
    """
    Main function to trigger Jenkins jobs
    .return:
    """

    if os.getenv('BASELINES_DATE'):
        baselines_date = os.getenv('BASELINES_DATE')
    else:
        baselines_date = datetime.today().strftime('%Y-%m-%d')

    url = '{}?build_date={}'.format(RELEASE_PLAN_DB_URL, baselines_date)
    try:
        get_request = requests.get(url)
        get_request.raise_for_status()
    except requests.HTTPError as http_error:
        print(http_error)
        sys.exit(1)

    baselines = get_request.json()

    if baselines:
        print('Checking baselines planned for {}...'.format(baselines_date))
        print('=' * 50)
        file_path = os.path.dirname(os.path.realpath(__file__))
        for baseline in baselines:
            project = baseline['baseline'].split('-')[0] if baseline['baseline'] else None
            release_id = baseline['line'] if baseline['line'] else None
            jenkins_job = baseline['build_job'][0] if baseline['build_job'] else None
            release_label = baseline['baseline'] if baseline['baseline'] else None
            modem_label = baseline['modem_label'].rsplit('_', 1)[0] \
                if baseline['modem_label'] else None

            print('Project: {}'.format(project))
            print('Release ID: {}'.format(release_id))
            print('Jenkins job: {}'.format(jenkins_job))
            print('Release label: {}'.format(release_label))
            print('Modem label: {}'.format(modem_label))

            if all(variable is not None for variable in
                   [project, release_id, jenkins_job, release_label, modem_label]):
                print('jenkins_trigger_weekly.py {} {} {} {} {}'.format(
                    project, release_id, jenkins_job, release_label, modem_label))
                os.system('python3 {}/jenkins_trigger_weekly.py {} {} {} {} {}'.format(
                    file_path, project, release_id, jenkins_job, release_label, modem_label))
            else:
                print("At least one of the required values is not defined")
            print('=' * 50)
    else:
        print("No baselines planned for {}".format(baselines_date))
        sys.exit(0)


if __name__ == '__main__':
    main()
