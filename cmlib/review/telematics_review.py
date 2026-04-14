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
# * Filename: telematics_review.py
# *
# * Description: Holds the abstraction for having a review assessment
# *
# *****************************************************************************
"""
import http
import os
import re
import urllib
from http import HTTPStatus

from cmlib.django.query import DjangoQuery
from cmlib.gerrit.labels import LabelVerified
from cmlib.object import TelematicsObject
from cmlib.gerrit.review import ChangeInfo, ReviewInput
from cmlib.gerrit.util import get_ticket_list_from_commit_msg, copyright_file_filter
from cmlib.gerrit.util import COPYRIGHT_ACCEPTED_PATTERN
from cmlib.repo.util import REVERT_PATTERN
from cmlib.review.telematics_message import ReviewerMessage
from cmlib.review.util import remove_unused_lines
from cmlib.util import util
from cmlib.util.util import NO_SCORE, COMMIT_MSG_PATH

NEWLINE = '\n'


class TelematicsReviewer(TelematicsObject):
    """ Abstracts the interaction with the SCM systems and their review mechanisms """

    def __init__(self, handler, change_id, revision_id=None):
        """ Constructor """
        self.handler = handler
        self.change_id = change_id
        self.rest_query = DjangoQuery()

        # Verdict
        self._accepted_review = True
        self._verified = LabelVerified.NO_SCORE  # Use NO_SCORE by default for review_type=init
        self._labels = {'Verified': self._verified}
        self._message = ReviewerMessage()

        # Cache
        self.changes = []

        # Defaults
        self.revision_id = None
        self.revision = self.get_revision(revision_id if revision_id else 'latest')
        self.account_info = self.handler.get_self_account_info()

        # Public
        if self.revision_id:
            self.branch = self.revision.branch
            self.project = self.revision.project

        # Privates
        self._commit_msg = None
        self._ticket_list = []
        self._denied_copyright = []
        self._suggested_porting = set()
        self._topic = None
        self._hashtags = []

    @property
    def accepted_review(self):
        """ Getter for accepted review """
        return self._accepted_review

    @property
    def verified(self):
        """ Getter for verified """
        return self._verified

    @verified.setter
    def verified(self, verified: LabelVerified):
        """ Sets the value for verified in a review """
        if not isinstance(verified, LabelVerified):
            raise TypeError('Only LabelVerified values are accepted')

        self._verified = verified

        # Update the labels as well
        self._labels['Verified'] = self._verified

    @property
    def verdict(self):
        """ Translates the value for accepted_review into human readable """
        return 'PASSED' if self._accepted_review else 'FAILED'

    @property
    def message(self):
        """ Getter for accepted review """
        return str(self._message)

    @message.setter
    def message(self, message):
        """ Add messages to stack """
        self._message.push(message)

    @property
    def commit_msg(self):
        """ Getter for commit_msg """
        if not self._commit_msg:
            self._commit_msg = self.handler.get_content(self.change_id, COMMIT_MSG_PATH, self.project, self.branch, self.revision_id)

        return self._commit_msg

    @property
    def ticket_list(self):
        """ Getter for ticket_list """
        if not self._ticket_list:
            ticket_list = get_ticket_list_from_commit_msg(self.commit_msg)
            self._ticket_list = sorted(ticket_list)

        return self._ticket_list

    @property
    def denied_copyright(self):
        """ Get file contents and check for copyrights

        @return: List of denied files
        """
        if not self._denied_copyright:
            self._denied_copyright = []  # Holds the non copyright compliant files

            revert = REVERT_PATTERN.search(self.commit_msg.get('content'))
            # Only conti packages are under inspection right now, probably
            # this will change and a pattern will replace the simple if statement
            if not re.match('p1/(package|project)/(conti|vivace)', self.project) or revert:
                print('Skip copyright verification for {}'.format(self.project))
                return self._denied_copyright
            if re.match('meta-', os.path.basename(self.project)):
                print('Skip copyright verification for bitbake layers {}'.format(self.project))
                return self._denied_copyright

            # Remove the commit message, filtered packages and deleted files
            review_files = self.handler.list_files(self.change_id, self.project, self.branch, self.revision_id)
            filtered_review_files = [f for f in review_files.items() if copyright_file_filter(f)]
            for file, _ in filtered_review_files:
                content = self.handler.get_content(self.change_id, file, self.project, self.branch, self.revision_id)
                match = COPYRIGHT_ACCEPTED_PATTERN.search(content.get('content'))
                if match:
                    print('Copyright matches: {}'.format(match.groups()), end=util.TAB)
                elif 'symlink' in content.get('content_type'):
                    print('Exclude symlink file:', end=util.TAB)
                elif 'gitlink' in content.get('content_type'):
                    print('Exclude submodule file:', end=util.TAB)
                else:
                    print('Copyright not found', end=util.TAB)
                    self._denied_copyright.append(file)

                print(file)

        return self._denied_copyright

    @property
    def suggested_porting(self):
        """ Calculates the branches """

        if not self._suggested_porting:
            data = {
                'project': self.project,
                'fields': 'revision,releases',
                'releases__enable': 'true'
            }
            porting = self.rest_query.send_get(data=data)
            porting = filter(remove_unused_lines, porting)
            # Filter revisions with hashes and sort them based in the priority
            self._suggested_porting = sorted(porting)

        return self._suggested_porting

    @property
    def topic(self):
        """ Retrieves the topic for a given review """
        if not self._topic:
            # The value might be already cached
            if self.revision.topic:
                # TODO: validate if the commit is a cherry-pick
                self._topic = self.revision.topic
            else:
                self._topic = self.handler.get_topic(self.change_id, self.project, self.branch)

        return self._topic

    @topic.setter
    def topic(self, topic):
        """ Sets remotely the topic for a given review """
        try:
            self._topic = self.handler.set_topic(self.change_id, self.project, self.branch, topic)
        except http.client.RemoteDisconnected as remote_disconnected:
            util.warning('[{}] Unable to set topic to {}'.format(remote_disconnected, topic))
        except urllib.error.HTTPError as http_error:
            if http_error.code == HTTPStatus.FORBIDDEN:
                util.warning('[{}] Unable to set topic to {}'.format(HTTPStatus.FORBIDDEN, topic))
            else:
                raise http_error

    @property
    def hashtags(self):
        """ Retrieves the hashtags for a given review """
        if not self._hashtags:
            self._hashtags = self.handler.get_hashtags(self.change_id, self.project, self.branch)

        return self._hashtags

    def print_suggested_porting(self):
        """ Give the __str__ representation for the list of suggested porting

        The layout goes like this:

            Branch: {branch} {variable width} Lines: ${release}[,${release}]
        """
        result = ""
        max_branch_len = max(len(port.revision) for port in self.suggested_porting)

        for port in self.suggested_porting:
            line = {
                'revision': port.revision,
                'width': max_branch_len,
                'releases': ', '.join(release for release in port.releases),
                'end': NEWLINE,
            }
            result += '\tBranch: {revision:<{width}} Lines: {releases} {end}'.format(**line)

        return result

    def get_revision(self, revision_id='latest'):
        """ Queries for all associated tags and retrieves the latest one

        @param revision_id:
        @return:
        """
        lookup_for_latest = revision_id == 'latest'

        if not self.changes:
            self.changes = self.handler.query_changes(self.change_id, flags=['ALL_REVISIONS'])

        # If not direct match use the newest one
        for change in reversed(self.changes):
            # choose the one which matches the revision or the latest
            if revision_id in change.revisions or lookup_for_latest:
                revision_id = change

        # If a value is found set it as id
        if isinstance(revision_id, ChangeInfo):
            self.revision_id = revision_id.current_revision

        return revision_id

    def reset_review(self):
        """ Leaves the review in a neutral Verified state """
        # Only reset if there's a previous state
        label = 'Verified'
        account_id = self.account_info.account_id
        votes = self.handler.list_votes(self.change_id, account_id)

        label_score = votes.get(label)
        if label_score and label_score != int(NO_SCORE):
            self.handler.delete_vote(self.change_id, account_id, label_id=label)

    def deny_review(self):
        """ Reject change """
        self._accepted_review = False

    def set_review(self):
        """ Sends the verdict to the remote review system """
        review_input = ReviewInput(self.message, self._labels)
        args = [self.change_id, self.project, self.branch, self.revision_id, review_input]
        review_info = self.handler.set_review(*args)

        # Print verification
        print("Verdict: ", review_info)
