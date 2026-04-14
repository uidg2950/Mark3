#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2020-2023 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     gerrit_add_reviewers.py
# *
# * Description: Hook for validating common/telematics repositories
# *
# *****************************************************************************
"""
import operator
import os
import re
import sys

from cmlib.documents.package_owner_report import exclude_uuid
from cmlib.gerrit.command import GerritCommand
from cmlib.gerrit.labels import LabelVerified
from cmlib.gerrit.util import get_owners, get_ticket_list_from_commit_msg
from cmlib.jira.util import check_jira_tickets
from cmlib.repo.util import REVERT_PATTERN
from cmlib.review.telematics_review import TelematicsReviewer
from cmlib.review.util import get_score, check_shebang, get_final_verdict
from cmlib.util import util
from cmlib.util.util import end_line, separator, empty_pattern
from cmlib.util.util import shebang_bash_pattern, shebang_python_pattern, shebang_groovy_pattern, \
shebang_yaml_pattern

# Prepare environment
try:
    BUIDIR = os.environ['BUIDIR']
    SCRDIR = os.environ['SCRDIR']
    DOCDIR = os.environ['DOCDIR']
except KeyError as key_error:
    raise BaseException("ERROR: environment not set") from key_error

MAX_PYTHON_SCORE = 10.0
NO_SCORE = LabelVerified.NO_SCORE
FAILS = LabelVerified.FAILS


def get_delta_python(summary):
    """Calculates the difference between the previous and current execution based on either the
    pre-calculated value or if a fresh new execution the complement to reach MAX_PYTHON_SCORE

    :param summary: string output provided by pylint
    :return:
    """
    pattern = r'Your code has been rated at '
    pattern += r'([+-]?\d+(?:.\d+))/10(?: \(previous run: ([+-]?\d+.\d{2})/10, ([+-]\d+.\d{2})\))?'
    if 'previous' in summary:
        delta = float(re.match(pattern, summary).group(3))
    else:
        delta = float(re.match(pattern, summary).group(1)) - MAX_PYTHON_SCORE

    return delta


def get_delta_shell(summary):
    """Calculates the difference between the previous and current execution based on two numbers

    :param summary:
    :return: int
    """
    # Here if we add issues (increases) the score lowers
    start, end = separator.split(summary)
    delta = int(end) - int(start)

    return delta


def add_owners(handler, package_owners, change_id, review_package, review_branch):
    """Based on a handler add the registered owners of the package under review skipping the
    already added people and the submitter

    :param handler: Gerrit Handler
    :param package_owners: list of people to be added
    :param change_id: Gerrit identification
    :param review_package: package name in gerrit
    :param review_branch: revision
    :return: None
    """

    # List the current reviewers
    gerrit_reviewers = handler.list_reviewers(change_id, review_package, review_branch)

    # Add the submitter to the reviewers list
    commit_info = handler.get_commit(change_id, review_package, review_branch)
    gerrit_reviewers.append(commit_info.author)

    # Extract email info
    current_reviewers = [_.email.lower() for _ in gerrit_reviewers if hasattr(_, 'email')]

    for owner in package_owners:
        if owner.email:
            if owner.email.lower() not in current_reviewers:
                print('Adding reviewer: {}'.format(owner.name))
                handler.add_reviewer(change_id, review_package, review_branch, owner)
            else:
                print('{} already added as reviewer'.format(owner.name))
        else:
            print('User {} does not have a corresponding email address'.format(owner.name))


def get_delta(code_type, summary, languages):
    """Gives the difference between the base score and the current score

    :param code_type: dictionary key for getting the resolution function
    :param summary:
    :param languages:
    :return:
    """
    # Calculate deltas
    get_delta_language = languages[code_type]['delta']
    delta = get_delta_language(summary)

    return delta


def get_resolution(code_type, summary, delta, languages):
    """Based on the code_type prints the human-readable code result

    :param code_type: dictionary key for getting the resolution function
    :param summary: Text output from the verification tools
    :param delta: difference between the previous and current score
    :param languages: dictionary information to retrieve functions
    :return:
    """
    # Calculate deltas
    get_resolution_language = languages[code_type]['resolution']
    resolution = get_resolution_language(summary, delta)

    return resolution


def get_resolution_python(summary, delta):
    """Based on the code_type prints the human-readable code result

    :param summary: Text output from the verification tools
    :param delta: difference between the previous and current score
    :return:
    """
    # Here the score is good if gets increased
    if 'previous' not in summary:
        summary = summary + ' Delta: ' + str(delta)

    return summary


def get_resolution_shell(summary, delta):
    """Based on the code_type prints the human-readable code result

    :param summary: Text output from the verification tools
    :param delta: difference between the previous and current score
    :return:
    """
    # Here if we add issues (increases) the score lowers
    start, end = separator.split(summary)
    return "Initial: {} Final: {} Delta: {}".format(start, end, delta)


def get_code_type(extensions):
    """Calculates which entry contains more functions and return its key

    :param extensions:
    :return:
    """
    code_type = ("unknown", 0)

    # Calculate lengths and store them in tuples of (language, #elements)
    lengths = [(k, len(v['files'])) for k, v in extensions.items()]
    # Calculate only if files are present
    if any(length[-1] for length in lengths):
        code_type = max(lengths, key=operator.itemgetter(1))

    return operator.getitem(code_type, 0)


LANGUAGES = {
    'shell': {
        'extension': 'sh',
        'pattern': re.compile(r'[.](sh|lib)$'),
        'shebang': shebang_bash_pattern,
        'files': [],
        'delta': get_delta_shell,
        'resolution': get_resolution_shell,
    },
    'python': {
        'extension': 'py',
        'pattern': re.compile(r'[.]py$'),
        'shebang': shebang_python_pattern,
        'files': [],
        'delta': get_delta_python,
        'resolution': get_resolution_python,
        'score': 'positive',                    # indicates a positive feedback is required
    },
    'groovy': {
        'extension': 'groovy',
        'pattern': re.compile(r'[.]groovy$'),
        'shebang': shebang_groovy_pattern,
        'files': [],
        'delta': get_delta_shell,
        'resolution': get_resolution_shell,
    },
    'yaml': {
        'extension': 'yml',
        'pattern': re.compile(r'[.]yml$'),
        'shebang': shebang_yaml_pattern,
        'files': [],
        'delta': get_delta_shell,
        'resolution': get_resolution_shell,
    },
    'unknown': {
        'extension': 'unknown',
        'pattern': empty_pattern,
        'shebang': empty_pattern,
        'delta': lambda delta: 0,
        'resolution': lambda summary, delta: 'Code not rated',
    },
}

def main():
    """

    :return:
    """
    # Command line arguments
    change_id = sys.argv[1]
    revision = sys.argv[2]
    code_type = sys.argv[3] if len(sys.argv) > 3 else None
    summary = sys.argv[4] if len(sys.argv) > 4 else None
    test_verdict = sys.argv[5] if len(sys.argv) > 5 else None

    # Review defaults
    message = ''
    package_owners = []

    try:
        build_log = os.environ['BUILD_URL']
        build_url_console = "{}consoleFull".format(build_log)
    except KeyError:
        build_log = build_url_console = ''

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

    branch = reviewer.branch
    project = reviewer.project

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

    # Commit message is used to check
    # initial review: ticket id
    # final review:  check for reverted commits

    if code_type and summary:

        is_revert = REVERT_PATTERN.search(commit_msg.get('content'))

        # If a revert is identified, skip the verification
        delta = 0 if is_revert else get_delta(code_type, summary, LANGUAGES)
        resolution = get_resolution(code_type, summary, delta, LANGUAGES)
        score = get_score(delta, test_verdict, code_type, LANGUAGES)
        accepted_review = score is LabelVerified.VERIFIED

        verdict = 'PASSED' if accepted_review else 'FAILED'
        log_type = 'consoleFull' if accepted_review else 'parsed_console'
        reviewer.verified = score

        util.header('Calculate OWNERS')
        if verdict == 'PASSED':
            package_owners = get_owners(gerrit_command, project, exclude_uuid)
        else:
            print('Skip Owner tagging')

        reviewer.message = get_final_verdict(message, resolution, verdict, build_log, log_type)

    else:
        # Init stage
        message += ' \n\n\n\t{buildgraph_url}'.format(buildgraph_url=build_url_console)

        # Verify ticket status
        ticket_list = get_ticket_list_from_commit_msg(commit_msg)
        [tickets_status, status_check, accepted_review] = check_jira_tickets(ticket_list)
        message += "\n \t [{}] TICKET STATUS:\t\t\t{}".format(status_check, tickets_status)

        # Initial verdict
        score = NO_SCORE if accepted_review else FAILS
        reviewer.verified = score

        util.header2('Calculate changed files')
        changed_files = gerrit_command.get_modified_files(change_id, project, branch, revision)

        for language_config in LANGUAGES.values():
            extension_pattern = language_config['pattern']
            language_config['files'] = [f for f in changed_files if extension_pattern.search(f)]

        # Categorize based on shebangs for files not categorized
        for filename in changed_files:

            # Check if it's already categorized
            if any(filename in v['files'] for k, v in LANGUAGES.items()):
                continue

            # Download the content to check for shebangs
            content = gerrit_command.get_content(change_id, filename, project, branch, revision)
            content_type = content.get('content', '')
            shebang = content_type.splitlines()[0]

            check_shebang(shebang, filename, LANGUAGES)

        # Save the analysis
        review_files_str = ""
        for language_config in LANGUAGES.values():
            extension = language_config['extension']
            file_list = language_config['files']
            files_extension_txt = ','.join(file_list)
            key = 'FILES_CHANGED_{}'.format(extension.upper())
            review_files_str += '{}={}'.format(key, files_extension_txt) + end_line

        # Calculate the evaluation to be run
        code_type = get_code_type(LANGUAGES)
        review_files_str += 'CODE_TYPE=' + code_type
        message += ' \n\n\n\t Code identified as: {}'.format(code_type)

        util.text_to_file('files_changed.txt', review_files_str, 'w+')

    # Add owners
    add_owners(gerrit_command, package_owners, change_id, project, branch)

    # Post results
    reviewer.set_review()

    # stop execution if (it's a init stage) and (it's not an accepted review)
    if not(code_type and summary) and (not accepted_review):
        exit_status = 'Ticket verification failed'
        raise BaseException(exit_status)


if __name__ == '__main__':
    main()
