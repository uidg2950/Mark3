import os
import re

from cmlib.repo.util import FILTER_BRANCH_PATTERN


def valid_baseline_name(baseline_directory, only_release=False):
    """filter daily builds, exclude PSV, PKY and other directories

    :return: a list of valid build names
    """
    baseline_directory = baseline_directory.lower()

    # Maybe we should create a whitelist regEX :D
    if 'psv' in baseline_directory:
        return
    elif only_release and 'jenkins' in baseline_directory:
        return
    # TODO release pattern for VuC
    elif baseline_directory == "otp_perf_kpis":
        return
    elif baseline_directory.startswith('otp-host'):
        return
    elif baseline_directory.startswith('otp-toolchain'):
        return
    elif baseline_directory.startswith('otp_conti_pckgs'):
        return
    elif baseline_directory.startswith('OTP_opensource'):
        return
    elif baseline_directory.startswith('otp'):
        return baseline_directory
    # CTP builds
    elif '-otp-' in baseline_directory:
        return baseline_directory
    # Now check for TVIP
    elif re.match(r'^tvip_vuc_v\d{2}.\d{2}.\d{2}_rh850[_\w\d]*$', baseline_directory, re.IGNORECASE):
        return baseline_directory


def filter_release_directories(release_directory):
    release_id = os.path.basename(release_directory)
    if FILTER_BRANCH_PATTERN.match(release_id):
        print('Skipping filtered release: {}'.format(release_id))
    else:
        return release_directory


def filter_execution_directories(execution_directory):
    """We skip the CI executions that are being stored in the same place for the releases

    :param execution_directory:
    :return:
    """
    if execution_directory.endswith('_CI'):
        return
    return execution_directory


def read_success_rate(handler, test_success_rate_file):
    """

    :param handler:
    :param test_success_rate_file:
    :return:
    """

    handler.read(test_success_rate_file)
    try:
        test_success_rate = handler['Test']['TEST_SUCCESS_RATE']
    except KeyError:
        test_success_rate = -1

    return test_success_rate


smoke_and_sanity = ['Smoke', 'Sanity']