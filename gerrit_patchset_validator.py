#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2016-2026 Aumovio SE GmbH., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     gerrit_patchset_validator.py
# *
# * Description: The verification script for all CI entries
# *
# *****************************************************************************
"""
import os
import re
import sys

from cmlib.confluence import COPYRIGHTS_URL, COMMIT_LOG_FORMAT_URL
from cmlib.confluence import UNTRACKED_FILES_URL, KLOCWORK_INSTRUCTIONS_URL
from cmlib.documents.package_owner_report import exclude_uuid
from cmlib.gerrit.command import GerritCommand
from cmlib.gerrit.labels import LabelVerified
from cmlib.gerrit.util import check_for_rebase, dependency_overlap
from cmlib.gerrit.util import convert_dependency_list, convert_dependency_list_str
from cmlib.gerrit.util import get_dependency_list_from_commit_msg, get_flags_list_from_commit_msg
from cmlib.gerrit.util import get_owners, get_urls
from cmlib.gerrit.util import is_valid_commit_msg
from cmlib.googletest.util import read_percentage, get_google_test_pass_rates
from cmlib.jira.util import check_jira_tickets, update_jira_link
from cmlib.repo.util import get_download_type
from cmlib.review.telematics_review import TelematicsReviewer
from cmlib.review.util import parse_build_flags
from cmlib.util import util
from cmlib.util.util import EMAIL_PATTERN
from cmlib.util.util import sh_files_list
from cmlib.jira.query import Query

# Constants
BLANK = util.BLANK
CHECK = util.CHECK
NOT_RUN = util.NOT_RUN
NO_SCORE = util.NO_SCORE
MINUS_TWO = util.MINUS_TWO
TAB = util.TAB
UNAVAILABLE = util.UNAVAILABLE
VOID = util.VOID
MERGE_LIST_PATH = util.MERGE_LIST_PATH
NOT_EXECUTED = util.NOT_AVAILABLE
# Test result constants
NOT_AVAILABLE = util.NOT_AVAILABLE
NOT_MANDATORY = util.NOT_MANDATORY
NULL = util.NULL
FAILED = util.FAILED
UNREQUIRED = util.UNREQUIRED


def main():
    """ Entry Point """

    # Command line arguments
    change_id = sys.argv[1]
    review_type = sys.argv[2]
    revision = sys.argv[3]
    release_id = sys.argv[4]
    make_package = sys.argv[5] if review_type != 'init' else 0
    make_image = sys.argv[6] if review_type != 'init' else 0
    # CSV of Jenkins jobs launched for testing
    # (e.g. HTP-APP-MDM9X28-2Y-CI-TEST,HTP-NAD-MDM9X28-2Y-CI-TEST)
    testing_job_names = sys.argv[7] if review_type != 'init' else None
    untracked_files = sys.argv[8] if review_type != 'init' else None
    kw_issues = int(sys.argv[9]) if review_type != 'init' else None
    kw_build = int(sys.argv[10]) if review_type != 'init' else None
    baseline_name = sys.argv[11] if review_type != 'init' else None
    framework_compilation_status = sys.argv[12] if review_type != 'init' else None
    framework_compilation_enabled = sys.argv[13] if review_type != 'init' else None
    google_test_enabled = sys.argv[14] if review_type != 'init' else None
    google_test_build = int(sys.argv[15]) if review_type != 'init' else None

    # Sanitize inputs
    make_package = int(make_package)
    make_image = int(make_image)
    release_id = release_id.lower()
    build_bootloader = make_package
    build_platform = make_image
    build_microsar = make_package
    job_results = 'success'
    framework_compilation_status = 0 if framework_compilation_status == 'success' else 1
    framework_compilation_enabled = 1 if framework_compilation_enabled == 'true' else 0
    google_test_enabled = google_test_enabled == 'true'

    # Test results are communicated via .properties files in the workspace
    test_success_rate = None
    if testing_job_names:
        # no testing has been performed
        if testing_job_names == 'null':
            testing_job_names = None
        # If HTP prefix is contained, it means testing jobs were launched in parallel
        elif testing_job_names.startswith("HTP-"):
            testing_job_names = testing_job_names.split(",")
        # This is an special case when the script is called by TVIP's CI
        # Then, the testing results are handled in backwards compatibility
        elif testing_job_names == 'failed':
            testing_job_names = None
            test_success_rate = -1
        else:
            try:
                test_success_rate = int(testing_job_names)
                testing_job_names = None
            except ValueError as verr:
                raise BaseException("ERROR: {verr}: Unable to convert '{value}' to integer".format(verr=verr, value=testing_job_names))

    # Success rate depends on the release_id
    SUCCESS_RATE = util.get_success_rate(release_id)

    # Review defaults
    # MERGE_LIST
    resolution = '\n'
    build_images_paths = []
    warning = ""
    test_log_url = ""
    package_owners = []                             # Adding owners to the review
    dependencies_refs_str = ''                      # Values used to promote properties
    accepted_tvip_strings = ['tvip_vuc', 'tvip']    # Accepted Tvip strings

    #
    # Environment entries
    #
    job_name = util.get_job_name()

    try:
        build_log = os.environ['BUILD_URL']
        build_url_console = "{}consoleFull".format(build_log)
        build_retrigger_url = "{}gerrit-trigger-retrigger-this".format(build_log)
        build_log_display = os.environ['RUN_DISPLAY_URL']
        build_url_display = "{}".format(build_log_display)
    except KeyError:
        build_log = 'NA'
        build_url_console = ''
        build_retrigger_url = ''
        build_url_display = ''
        util.warning('BUILD_URL or RUN_DISPLAY_URL not found in the environment')

    # Start execution
    util.header2('Get Change-Id information')
    gerrit_command = GerritCommand()
    reviewer = TelematicsReviewer(gerrit_command, change_id, revision)
    review = reviewer.revision
    commit_msg = reviewer.commit_msg

    # If the review cannot be modified, do not even try
    if review.status in ['MERGED', 'ABANDONED']:
        raise BaseException('Review is already closed: {}'.format(review.status))

    # First thing to do is to reset the status to avoid rebase to be committed
    reviewer.reset_review()

    all_revisions = gerrit_command.query_changes(commit_id=revision, flags=['ALL_REVISIONS'])
    current_revision = gerrit_command.get_commit(change_id, review.project, review.branch, revision)

    revision_number = all_revisions[-1].revisions[revision].number
    revision_ref = all_revisions[-1].revisions[revision].ref
    revision_refspec = '/'.join(revision_ref.split('/')[-2:])

    # Get the commit MSG, if we retrieve from the  current_revision.message property
    util.header2('Commit msg')
    print(commit_msg.get('content'))

    util.header2('Topic')
    if reviewer.topic:
        # Logic to reset topic goes here in case is needed in the future
        print('Topic already present: ', reviewer.topic)
    else:
        # For now we'll stick to a list of space separated tickets
        reviewer.topic = ' '.join(reviewer.ticket_list)
    print(reviewer.topic)

    # Sh scripts verification #
    util.header2('Sh Script files verification')
    currentdir = os.path.dirname(os.path.realpath(__file__))
    parentdir = os.path.dirname(currentdir)
    changed_files = gerrit_command.get_modified_files(change_id, review.project, review.branch, revision)

    # Topic Verification
    ticket_subject = commit_msg['content']
    ticket_subject = ticket_subject.split(":")[0].strip()
    # Setting ticket in commit message as the Parent ticket
    parent_ticket = reviewer.topic if reviewer.topic == ticket_subject else ticket_subject

    # Checking sh files in the change
    sh_files = []
    sh_files_count = 0
    for cfile in changed_files:
        if cfile.split('/')[-1].endswith(".sh"):  # Removing Path
            sh_files.append(cfile)

    if sh_files:
        # Verifying sh_files against sh_files_list
        for f in sh_files:
            if f.split('/')[-1] in sh_files_list:  # Removing Path
                sh_files_count += 1

        # If count != 0, means that a new sub-task should be created
        if sh_files_count != 0:
            print("> Modification detected in the Sh file")
            print("> Creating Verification sub-task")
            jira_querier = Query()
            new_issue = jira_querier.create_related_story(parent_ticket,sh_files)
        else:
            print("> No Sh Scripts in the target list modified!!")
    else:
        print("> No Sh Scripts modified!!")

    util.header2('Check if rebase is possible')
    [is_on_top, parent_branches] = check_for_rebase(gerrit_command, review.project, review.branch, current_revision)

    util.header2('Check commit message for dependencies')
    dependency_list = get_dependency_list_from_commit_msg(gerrit_command, change_id, commit_msg, release_id)

    flags_list = get_flags_list_from_commit_msg(commit_msg)

    util.header2('Get related changes')
    related_changes = gerrit_command.get_related_changes(change_id, review.project, review.branch)

    # Set the download type based on the next conditions
    repo_download_type = get_download_type(current_revision, related_changes)

    # Retrieve information from JIRA
    util.header2('Check JIRA tickets')
    [tickets_status, status_check, accepted_review] = check_jira_tickets(reviewer.ticket_list)

    # 1) JIRA tickets verdict
    resolution += "\n \t [{check}] TICKET STATUS:\t\t\t{status}".format(status=tickets_status, check=status_check)

    if not accepted_review:
        reviewer.deny_review()
    else:
        util.header2('Check Linkage in JIRA to gerrit')
        link_title = commit_msg.get('content').splitlines()[0].split(':', 1)[1]
        [tickets_status, status_check, accepted_review] = update_jira_link(reviewer.ticket_list, gerrit_command.get_change_url(change_id), link_title)

        if not accepted_review:
            reviewer.deny_review()
        resolution += "\n \t [{check}] JIRA LINK:\t\t\t{status}".format(status=tickets_status, check=status_check)

    # 2) Verify email
    owner = gerrit_command.get_account(review.owner.account_id, detail=True)
    if not (owner.email and EMAIL_PATTERN.match(owner.email)):
        print("Email verification -temporarily- Disabled!")
        #reviewer.deny_review()
        #resolution += "\n \t EMAIL: \t\t\t'{}' is not an accepted value".format(owner.email)

    # 3) Verify Depends-On field point to the main repository or not
    # At this moment the dependencies are simple str entries in a list
    # covert them to Dependency objects
    util.header2('Convert dependencies')
    dependency_refs_list = convert_dependency_list(gerrit_command, dependency_list)

    # Remove the entry point change
    dependency_refs_list = [dep for dep in dependency_refs_list if dep.ref != revision_refspec]

    # Check if two dependencies overwrite each others
    if dependency_overlap(review, dependency_refs_list):
        reviewer.deny_review()
        warning += "\n\n\tERROR: Dependencies point to the same project/branch '{} {}'".format(
            review.project, review.branch)
    # End first round of verdict judgment

    # There are two kinds of validation
    #   init: which starts the whole pipeline
    #   review: gathers compilation and testing feedback to provide a final verdict.
    if review_type == 'init':

        # Copyright verdict: this only applies for the 'init' stage as files cannot be modified at
        # the end of the execution.
        util.header2('Check copyright headers')
        if reviewer.denied_copyright:
            offending = ', '.join(reviewer.denied_copyright)
            reviewer.deny_review()
            resolution += "\n \t [{}] COPYRIGHT:\t\t\t{}".format(BLANK, offending)

        # Build modifiers
        filtered_flags_list = parse_build_flags(flags_list)

        # Transform dependencies to a list of package:review
        dependencies_refs_str = convert_dependency_list_str(dependency_refs_list)

        # Check basic commit msg format
        if not is_valid_commit_msg(commit_msg):
            reviewer.deny_review()
            resolution += "\n \t [ ] COMMIT LOG FORMAT:\t\t\t{}".format(COMMIT_LOG_FORMAT_URL)

    elif review_type == 'review':

        [package_log_url, build_images_paths, kw_report_url, gt_report_url] = get_urls(release_id, job_name, baseline_name, review.number, revision_number)

        compilation = make_package
        framework_compilation = 0
        image_creation = make_image
        bootloader_compilation = build_bootloader
        platform_compilation = build_platform
        microsar_compilation = build_microsar

        # Default values for review
        compilation_check = CHECK
        fw_compilation_check = CHECK
        bootloader_check = CHECK
        platform_check = CHECK
        microsar_check = CHECK
        testing_check = CHECK

        ##
        ## Second verdict validation
        ##
        # 5) Compilation and image creation
        if release_id in accepted_tvip_strings:
            if build_bootloader:
                bootloader_compilation = '{}!=0'.format(build_bootloader)
                bootloader_check = BLANK
                reviewer.deny_review()
            if build_platform:
                platform_compilation = '{}!=0'.format(build_platform)
                platform_check = BLANK
                reviewer.deny_review()
            resolution += "\n \t [{check}] BOOTLOADER COMPILATION:\t\t\t{compilation}".format \
                (compilation=bootloader_compilation, check=bootloader_check)
            resolution += "\n \t [{check}] PLATFORM COMPILATION:\t\t\t{compilation}".format \
                (compilation=platform_compilation, check=platform_check)
        elif release_id == "tvip_microsar":
            if build_microsar:
                microsar_compilation = '{}!=0'.format(build_microsar)
                microsar_check = BLANK
                reviewer.deny_review()
            resolution += "\n \t [{check}] MICROSAR COMPILATION:\t\t\t{compilation}".format \
                (compilation=microsar_compilation, check=microsar_check)
        else:
            if framework_compilation_enabled:
                if framework_compilation_status:
                    framework_compilation = '{}!=0'.format(framework_compilation_status)
                    fw_compilation_check = BLANK
                    reviewer.deny_review()
                resolution += "\n \t [{check}] FW-COMPILATION:\t\t\t{compilation}".format \
                    (compilation=framework_compilation, check=fw_compilation_check)

            if make_package:
                compilation = '{}!=0'.format(compilation)
                compilation_check = BLANK
                reviewer.deny_review()
            resolution += "\n \t [{check}] COMPILATION:\t\t\t{compilation}".format \
                (compilation=compilation, check=compilation_check)

            if make_image:
                code = '{}!=0'.format(image_creation)
                reviewer.deny_review()
                resolution += "\n \t [{check}] IMAGE CREATION:\t\t\t{code}".format(code=code, check=BLANK)

        # 6) Check files not tracked by git
        if untracked_files != '0':
            reviewer.deny_review()
            untracked_file_resolution_template = "\n \t [{check}] UN(TRACKED|COMMITTED) FILES:\t\t\t{files}"
            # Format the output per line
            for project in untracked_files.split(';'):
                resolution += untracked_file_resolution_template.format(files=project, check=BLANK)

            # Add help string
            resolution += "\n \t\t + How to fix: {}".format(UNTRACKED_FILES_URL)

        # 7) Google Test
        if google_test_enabled:

            # First check the compilation went well
            if google_test_build > 0:
                reviewer.deny_review()
                compilation = '{}!=0'.format(google_test_build)
                resolution += "\n \t [ ] GOOGLE TEST BUILD:\t\t\t{status}".format(status=compilation)
            else:
                # If the build was successful, check the actual test results
                properties_file = os.path.join(os.getcwd(), 'google_test.properties')
                if not os.path.exists(properties_file):
                    util.warning('{} not found in workspace'.format(properties_file))
                else:
                    properties = util.load_properties(properties_file)

                    # Create dictionary with previous success rates of coverages
                    prev_success_rates = {key: value for key, value in properties.items() if 'Previous' in key}

                    # Update properties dictionary
                    for key in prev_success_rates.keys():
                        if key in properties:
                            properties.pop(key)

                    # Remove Previous string from the key and update value to integer
                    temp_dict = prev_success_rates.copy()
                    for key, value in temp_dict.items():
                        new_key = key.replace('Previous ', '')
                        new_value = read_percentage(value)
                        prev_success_rates[new_key] = new_value
                        prev_success_rates.pop(key)
                    del temp_dict

                    # Get the success rates with updates from previous executions
                    success_rates = get_google_test_pass_rates(prev_success_rates)

                    for key, value in sorted(properties.items(), reverse=True):
                        compare_sign = '>='
                        google_test_check = CHECK
                        percentage = read_percentage(value)
                        success_rate = success_rates.get(key, 0)
                        pass_threshold = 1
                        if key == 'Line Coverage':
                            pass_threshold = 0.9

                        if percentage < success_rate * pass_threshold:
                            compare_sign = '<'
                            google_test_check = BLANK
                            reviewer.deny_review()

                        gtesting = '{}% {} {}%'.format(percentage, compare_sign, success_rate)
                        resolution += "\n \t [{check}] UT {category}:\t\t{gtest_rate}".format(
                            gtest_rate=gtesting, check=google_test_check, category=key)
        # END: Google Test

        # 8) Klocwork
        # Check if Klocwork actually built something
        if kw_build > 0:
            reviewer.deny_review()
            resolution += "\n \t [{check}] KW BUILD:\t\t{status}".format(status=kw_build, check=BLANK)
        elif kw_issues >= 0:
            check = CHECK if kw_issues == 0 else BLANK
            resolution += "\n \t [{check}] KLOCWORK ISSUES:\t\t\t{}".format(kw_issues, check=check)
            if kw_issues > 0:
                reviewer.deny_review()
                resolution += "\n\n\n + False Positives? Check how to Defer the issues:"
                resolution += "\n\n\t {}".format(KLOCWORK_INSTRUCTIONS_URL)

        # 9) Validation for Testing results
        if testing_job_names:
            for testing_job_name in testing_job_names:
                testing_check = CHECK
                properties_file = '{}.properties'.format(testing_job_name)
                domain = testing_job_name.split('-')
                domain = domain[1] if domain is not None else "Unknown"

                if not os.path.isfile(properties_file):
                    util.warning('{} not found in workspace'.format(properties_file))
                    testing_check = NOT_RUN
                    reviewer.deny_review()  # Test rate not checked right now
                    testing = NOT_AVAILABLE
                    properties = None
                else:
                    properties = util.load_properties(properties_file)
                    if properties and 'TEST_SUCCESS_RATE' in properties:
                        test_success_rate = properties['TEST_SUCCESS_RATE'].lower()
                        print('{testing_job_name} : {test_success_rate}'.format \
                                  (testing_job_name=testing_job_name,
                                   test_success_rate=test_success_rate))

                        # Sanitize success rate
                        if test_success_rate:
                            # no testing has been performed
                            if test_success_rate == 'null':
                                test_success_rate = NULL
                            elif test_success_rate == 'failed':
                                test_success_rate = FAILED
                            elif test_success_rate == 'unrequired':
                                test_success_rate = UNREQUIRED
                            else:
                                try:
                                    test_success_rate = int(test_success_rate)
                                except ValueError as verr:
                                    raise BaseException(
                                        "ERROR: {verr}: Unable to convert '{value}' to integer".format \
                                            (verr=verr, value=test_success_rate))

                        testing = NOT_AVAILABLE if test_success_rate is NULL else '{}%'.format(
                            test_success_rate)
                        if test_success_rate is not NULL:  # 0 is a valid test_success_rate value
                            if SUCCESS_RATE > test_success_rate > UNREQUIRED:
                                # Jobs that do not execute testing contain a non positive test result
                                testing = '{} < {}%'.format(testing, SUCCESS_RATE)
                                testing_check = BLANK
                                reviewer.deny_review()  # Test rate not checked right now
                            elif test_success_rate == UNREQUIRED:
                                testing_check = NOT_RUN
                                testing = NOT_MANDATORY
                        else:
                            testing_check = NOT_RUN
                            reviewer.deny_review()
                    else:
                        testing_check = BLANK
                        reviewer.deny_review()  # Test rate not checked right now

                if properties and 'TEST_LOG_URL' in properties:
                    test_log_url = properties['TEST_LOG_URL']
                else:
                    test_log_url = ""

                resolution += "\n \t [{check}] TEST SUCCESS RATE ({domain}):\t\t{testing}".format \
                    (check=testing_check, domain=domain, testing=testing)

                if test_log_url:
                    resolution += "\n\n\t\t * Test Execution ({domain}) : {test_log_url}".format \
                        (domain=domain, test_log_url=test_log_url)

        # No parallel testing jobs were triggered, so handling in backwards compatibility mode
        else:
            testing = NOT_AVAILABLE if test_success_rate is NULL else '{}%'.format(
                test_success_rate)

            if test_success_rate is not NULL:  # 0 is a valid test_success_rate value
                compare_sign = '=' if test_success_rate == SUCCESS_RATE else '<'
                testing = '{} {} {}%'.format(testing, compare_sign, SUCCESS_RATE)

                if SUCCESS_RATE > test_success_rate > UNREQUIRED:
                    # Jobs that do not execute testing contain a non positive test result
                    testing_check = BLANK
                    reviewer.deny_review()  # Test rate not checked right now

                if testing_job_names is not None:
                    resolution += "\n \t [{check}] TEST SUCCESS RATE:\t\t{testing}".format \
                        (testing=testing, check=testing_check)

        #
        # General warnings
        #
        if parent_branches and review.branch not in parent_branches:
            resolution += "\n\n * Warning:"
            resolution += "\n\n\t Parent branch is different than current branch"
            resolution += "\n\t\t [{}] <-- [{}]".format(','.join(parent_branches), review.branch)

        if not is_on_top:
            resolution += "\n\n * Warning:"
            resolution += "\n\n\t Review is not on top of the latest commit of the branch (REBASE)"
    # End of init-review check

    #
    # Based on the preliminary status let's see if we can start
    #
    log_type = 'consoleFull' if reviewer.accepted_review else 'parsed_console'

    if reviewer.accepted_review:
        if review_type == 'init':
            if release_id == 'tvip':
                reviewer.message = ' Graph view for ALL triggered variants (Blue Ocean):'
                reviewer.message = '\n\t{buildgraph_url}'.format(buildgraph_url=build_url_display)
            else:
                reviewer.message = ' Automated verification pipeline has started:'
                reviewer.message = '\n\t{buildgraph_url}'.format(buildgraph_url=build_url_console)

            if warning:
                reviewer.message = warning

            util.header2('Promote to next job')
            properties_text = ''
            properties_text += 'REPO_DOWNLOAD_TYPE={}\n'.format(repo_download_type)
            properties_text += 'DEPENDS_ON={}\n'.format(dependencies_refs_str)
            properties_text += 'GERRIT_PATCHSET_STATUS={}\n'.format(review.status)
            for build_flag in filtered_flags_list:
                properties_text += build_flag + '\n'

            # I know you want to use a multi-line string but some scripts from pipelines look for \n and not \r\n
            properties_filename = '{}.properties'.format(job_name)
            util.text_to_file(properties_filename, properties_text, 'w+')

        elif review_type == 'review':
            reviewer.verified = LabelVerified.VERIFIED
            reviewer.message = ' * Summary: {}'.format(resolution)
            reviewer.message = ' * Build Log: {}{type}'.format(build_log, type=log_type)
            reviewer.message = ' * Package Build Logs: {}'.format(package_log_url)
            for build_images_path in build_images_paths:
                reviewer.message = ' * Build Images (24hrs): {}'.format(build_images_path)

            # "related to" story created in case of shell files modified
            if sh_files_count > 0:
                reviewer.message = ' * New Story "related to": {}'.format(new_issue)

            if kw_issues > 0:
                reviewer.message = ' * Klocwork report: {}'.format(kw_report_url)

            if google_test_enabled:
                reviewer.message = ' * Coverage report: {}'.format(gt_report_url)

            if release_id not in accepted_tvip_strings:
                reviewer.message = ' * Trigger another execution: {}'.format(build_retrigger_url)

            reviewer.message = '\n * SysInt verdict: {}'.format(reviewer.verdict)

            if reviewer.suggested_porting:
                reviewer.message = '\n\n\n * Suggested Porting: \n\n'
                reviewer.message = reviewer.print_suggested_porting()

            util.header2('Calculate owners')
            if not any(re.match(r'no-owner(?:s)?', flag) for flag in flags_list):
                package_owners = get_owners(gerrit_command, review.project, exclude_uuid, owner_residual_filter="conmod")

                owners_str = ','.join(owner.name for owner in package_owners)
                reviewer.message = '\n Added Owners: {owners}'.format(owners=owners_str)
            else:
                print("Skipping due to flag modifier")
        else:
            raise BaseException('review_type not supported')
    else:
        reviewer.verified = LabelVerified.FAILS
        reviewer.message = ' * Summary: {}'.format(resolution)
        reviewer.message = '\n * Build Log: {}{type}'.format(build_log, type=log_type)
        if build_images_paths and (not make_image):
            for build_images_path in build_images_paths:
                reviewer.message = '\n * Build Images (24hrs): {}'.format(build_images_path)

        # "related to" story created in case of shell files modified
        if sh_files_count > 0:
            reviewer.message = ' * New Story "related to": {}'.format(new_issue)

        # Add reference to OSRB Copyright examples
        if reviewer.denied_copyright:
            resolution += "\n\n\n + Samples of Copyright\n\n\t {}".format(COPYRIGHTS_URL)

        if review_type == 'review':
            reviewer.message = ' * Package Build Logs: {}'.format(package_log_url)
            if framework_compilation_enabled:
                package_log_url = package_log_url.replace(job_name, "{}-MIDDLEWARE".format(job_name))
                reviewer.message = ' * Package Build Logs (middleware): {}'.format(package_log_url)
            if kw_issues > 0:
                reviewer.message = ' * Klocwork report: {}'.format(kw_report_url)

        if release_id not in accepted_tvip_strings:
            reviewer.message = ' * Trigger another execution: {}'.format(build_retrigger_url)

        if warning:
            reviewer.message = warning

        reviewer.message = '\n * SysInt verdict: {}'.format(reviewer.verdict)

    util.header2('VERDICT')
    if review_type == 'review' and release_id in accepted_tvip_strings:
        # Save message to a <job_name>.review file to use in the melded report if multiple CIs
        review_filename = '{}.review'.format(job_name)
        util.text_to_file(review_filename, reviewer.message, 'w+')
    else:
        print(reviewer.message)

    if reviewer.accepted_review and review_type == 'review':
        util.header2('Verifying Reviewers')
        gerrit_reviewers = gerrit_command.list_reviewers(change_id, review.project, review.branch)
        # when a review has no email this will break ;)
        current_reviewers = [gr.email for gr in sorted(gerrit_reviewers) if hasattr(gr, 'email')]

        for owner in package_owners:
            if owner.email not in current_reviewers:
                print('Adding reviewer: {}'.format(owner.name))
                gerrit_command.add_reviewer(change_id, review.project, review.branch, owner)
            else:
                print('{} already added as reviewer'.format(owner.name))

    # For tvip, let Jenkins master job do the verdict, based on melded validation
    if release_id in accepted_tvip_strings:
        if review_type == 'review' and not reviewer.accepted_review:
            job_results = 'failed'
        util.header("PROMOTE ENV VARIABLES")
        properties_text = 'JOB_RESULTS=' + job_results + '\n'
        properties_filename = '{}.properties'.format(job_name)
        util.text_to_file(properties_filename, properties_text, 'w+')

    # For tvip, let Jenkins master job do the verdict, based on melded validation
    if (release_id not in accepted_tvip_strings) or review_type != 'review':
        reviewer.set_review()

    # stop execution of further steps
    if review_type == 'init' and not reviewer.accepted_review:
        raise BaseException('Ticket/copyright verification failed')


if __name__ == '__main__':
    main()
