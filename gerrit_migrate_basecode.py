#!/usr/bin/python
"""
# ******************************************************************************
# *
# * (c) 2019 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:   gerrit_migrate_basecode.py
# *
# * Description:
# *
# ******************************************************************************
"""
import sys

from cmlib.gerrit.command import GerritCommand
from cmlib.gerrit.review import ReviewInput
from cmlib.util.util import header, MINUS_ONE


def main():
    """

    :return:
    """

    # Command line arguments
    branch_pairs = sys.argv[1:] # list of pair of old_branch:new_branch

    # Start proccessing
    branch_pairs = [branch_pair.split(':') for branch_pair in branch_pairs]

    message_template = "Automated ticket status review"
    message_template += "\n\n\t\tBranch '{}' will not longer be maintained by CI"
    message_template += "please migrate to '{}'"

    query_template = "branch:{old_branch} -status:draft status:open"

    labels = {'Code-Review': MINUS_ONE}
    gerrit_command = GerritCommand()

    for old_branch, new_branch in branch_pairs:
        header("Checking for open reviews open against {}".format(old_branch))
        query = query_template.format(old_branch=old_branch)
        message = message_template.format(old_branch, new_branch)
        open_reviews = gerrit_command.query_changes(query=query)

        for open_review in open_reviews:
            change_id = open_review.change_id
            review_package = open_review.project

            review_input = ReviewInput(message, labels)
            review_info = gerrit_command.set_review(change_id, review_package, old_branch,
                                                    review_input=review_input)
            print(review_info)


if __name__ == '__main__':
    main()
