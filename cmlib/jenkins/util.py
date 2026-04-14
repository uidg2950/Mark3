import re
import os
import configparser


from xml.etree import ElementTree as ET

from cmlib.util import shared_drive

# Pattern of test_success_rate.txt path in test log which runs in linux
test_rate_pattern = "/u01/app/jenkins/documents/{release}/{baseline}/test_reports_{domain}/{atype}/TP_BELL_{domain}_{atype}{variant}/\d*-\d*/test_success_rate.txt"


def get_test_rate(log, release, baseline, domain, atype, variant=None):
    variant = "" if not variant else "_{}".format(variant)
    file_name = test_rate_pattern.format(release=release, baseline=baseline, domain=domain, atype=atype, variant=variant)
    file = re.findall(file_name, log)
    result = None
    total_test_count = 0
    passed_test_count = 0
    if file:
        file = file if isinstance(file, str) else file[-1]
        if os.name == 'nt':
            # Need to translate path for windows format
            file = file.replace('/', '\\')
            file = file.replace(r'\u01\app\jenkins', r'\\{}'.format(shared_drive))
        print("Reading {}".format(file))
        test_success_results = configparser.ConfigParser()
        try:
            test_success_results.read(file)
            result = test_success_results['Test']['TEST_SUCCESS_RATE']
            total_test_count = test_success_results ['Test']['TOTAL_TEST_CASES_COUNT']
            passed_test_count = test_success_results ['Test']['PASSED_TEST_CASES_COUNT']

        except FileNotFoundError:
            error_msg = '{} not found'.format(file)
            raise BaseException(error_msg)
    if not result:
        print("No test rate available, Testing Pipeline Failed!")
    return result, total_test_count, passed_test_count


def generate_plugin_project(project, branches, compare_type='PLAIN'):
    """ Generates plugins projects

    :return:
    """
    str_branches = ""
    for branch in branches:
        str_branches += branch_template.format(branch=branch, compare_type=compare_type)
    gerrit_project_element_txt = plugin_template.format(project=project, branches=str_branches)
    return ET.fromstring(gerrit_project_element_txt)


plugin_template = """
            <com.sonyericsson.hudson.plugins.gerrit.trigger.hudsontrigger.data.GerritProject>
              <compareType>PLAIN</compareType>
              <pattern>{project}</pattern>
              <branches>
                {branches}
              </branches>
              <disableStrictForbiddenFileVerification>false</disableStrictForbiddenFileVerification>
            </com.sonyericsson.hudson.plugins.gerrit.trigger.hudsontrigger.data.GerritProject>
"""
branch_template = """
<com.sonyericsson.hudson.plugins.gerrit.trigger.hudsontrigger.data.Branch>
  <compareType>{compare_type}</compareType>
  <pattern>{branch}</pattern>
</com.sonyericsson.hudson.plugins.gerrit.trigger.hudsontrigger.data.Branch>
"""