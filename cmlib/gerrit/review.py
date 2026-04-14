#!/usr/bin/python
"""
# *****************************************************************************
# *
# *  (c) 2016-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename: gerrit/review.py
# *
# *****************************************************************************
"""
import json
from datetime import datetime

from cmlib.gerrit.accounts import AccountInfo
from cmlib.gerrit.author import Author
from cmlib.gerrit.current_patchset import CurrentPatchSet
from cmlib.gerrit.labels import LabelVerified
from cmlib.object import TelematicsObject
from cmlib.gerrit.response import GerritResponse
from cmlib.gerrit.revisions import Revisions
from cmlib.util.util import NO_SCORE, utc_to_local


class ChangeInfo(TelematicsObject):
    """ The ChangeInfo entity contains information about a change.

    https://gerrit-review.googlesource.com/Documentation/rest-api-changes.html#change-info
    """

    def __init__(self, attrs=None):
        """

        :param attrs:
        """
        if not attrs:
            attrs = dict()

        # Mandatory attributes
        self.id = None
        self.project = None
        self.branch = None
        self.change_id = None
        self.subject = None
        self.status = None
        self.created = None
        self.updated = None
        self.insertions = None
        self.deletions = None
        self._number = None
        self.owner = None

        # Optional Attributes
        self.current_patchset = None
        self.revisions = {}
        self.updated = None
        self.topic = None
        self.hashtags = None
        self.submittable = None
        self.cherry_pick_of_change = None
        self.cherry_pick_of_patch_set = None
        self.revert_of = None

        for key, value in attrs.items():
            if key == 'owner':
                if not isinstance(value, AccountInfo):
                    self.owner = Author(value)
                else:
                    self.owner = value
            elif key == 'currentPatchSet':
                self.current_patchset = CurrentPatchSet(value)
            elif key == 'revisions':
                for revision, pack in value.items():
                    self.revisions.update({revision: Revisions(pack)})
            else:
                setattr(self, key, value)

    @property
    def number(self):
        """ Property for self._number """
        return self._number

    @property
    def last_updated(self):
        """ Based on the current timezone calculate the last time the change was updated """
        merged_at = datetime.strptime(self.updated, '%Y-%m-%d %H:%M:%S.%f000')
        merged_at = utc_to_local(merged_at).strftime('%D %H:%M:%S')

        return merged_at

    @property
    def last_updated_datetime(self):
        """ Return the last update value in datetime """
        return datetime.strptime(self.last_updated, '%x %H:%M:%S')


class ReviewInput(TelematicsObject):
    """ Holds the representation for a ReviewInput

    https://gerrit-review.googlesource.com/Documentation/rest-api-changes.html#review-input
    """

    def __init__(self, message, labels=None, reviewers=None):

        # The message to be added as review comment
        self.message = message

        # Apply this tag to the review comment message, votes.
        # Tags may be used by CI or other automated systems to distinguish
        # them from human reviews. Comments with specific tag values can be
        # filtered out in the web UI
        self.tag = 'jenkins'

        # The votes that should be added to the revision as a map that maps
        # the label names to the voting values.
        self.labels = labels if labels else {"Verified": NO_SCORE}

        # Only set the reviewers if there's one present
        if reviewers:
            self.reviewers = reviewers

        # self.comments = CommentInput()
        # self.robot_comments = RobotCommentInfo()
        # self.strict_labels = None
        # self.drafts = None
        # self.notify = None
        # self.omit_duplicate_comments = None
        # self.on_behalf_of = None


class ReviewResult(GerritResponse):
    """ Contains information regarding the updates that were made to a review.

    https://gerrit-review.googlesource.com/Documentation/rest-api-changes.html#review-result
    """
    def __init__(self, attrs=None):
        self.labels = None
        self.reviewers = None
        self.ready = None

        if not attrs:
            attrs = dict()

        for key, value in attrs.items():
            setattr(self, key, value)


class ReviewInputEncoder(json.JSONEncoder):
    """ Helps to encode the dictionary data sent to the server """
    def default(self, o):
        if isinstance(o, AccountInfo):
            # reviewer = "{full_name} <{email}>".format(full_name=obj.name, email=obj.email)
            return {'reviewer': o.username}
        elif isinstance(o, LabelVerified):
            return o.value
        # Let the base class default method raise the TypeError
        return json.JSONEncoder.default(self, o)


class ReviewerInput(GerritResponse):
    """ Holds the representation for a ReviewInput

    https://gerrit-review.googlesource.com/Documentation/rest-api-changes.html#reviewer-input
    """
    def __init__(self, attrs=None):
        """

        :param attrs:
        :return:
        """
        self.reviewer = None
        self.state = None
        self.confirmed = None
        self.notify = None
        self.notify_details = None

        if not attrs:
            attrs = dict()

        for key, value in attrs.items():
            setattr(self, key, value)


class ReviewerResult(GerritResponse):
    """ The ReviewerResult entity describes the result of modifying reviewers of a change.

    https://gerrit-review.googlesource.com/Documentation/rest-api-changes.html#reviewer-result
    """
    def __init__(self, attrs=None):
        self.input = None
        self.reviewers = None
        self.ccs = None
        self.removed = None
        self.error = None
        self.confirm = False

        if not attrs:
            attrs = dict()

        for key, value in attrs.items():
            setattr(self, key, value)


class ReviewerInfo(AccountInfo):
    """ The ReviewerInfo entity contains information about a reviewer and its votes on a change.

    https://gerrit-review.googlesource.com/Documentation/rest-api-changes.html#reviewer-info
    """
    def __init__(self, attrs=None):
        self.approvals = None

        if not attrs:
            attrs = dict()

        super(ReviewerInfo, self).__init__(attrs)


class DeleteVoteInput(GerritResponse):
    """ The DeleteVoteInput entity contains options for the deletion of a vote.

    https://gerrit-review.googlesource.com/Documentation/rest-api-changes.html#delete-vote-input
    """
    def __init__(self, attrs=None):
        """

        :param attrs:
        :return:
        """
        self.label = None
        self.notify = None
        self.notify_details = None

        if not attrs:
            attrs = dict()

        for key, value in attrs.items():
            setattr(self, key, value)


class TopicInput(GerritResponse):
    """ The TopicInput entity contains information for setting a topic.

    https://gerrit-review.googlesource.com/Documentation/rest-api-changes.html#topic-input
    """
    def __init__(self, attrs=None):
        self.topic = r''

        if not attrs:
            attrs = dict()

        for key, value in attrs.items():
            setattr(self, key, value)


class HashtagsInput(GerritResponse):
    """ The HashtagsInput entity contains information about hashtags to add/remove from a change.

    https://gerrit-review.googlesource.com/Documentation/rest-api-changes.html#hashtags-input
    """

    def __init__(self, attrs=None):
        self.add = ['']
        self.remove = ['']

        if not attrs:
            attrs = dict()

        for key, value in attrs.items():

            if not isinstance(value, list):
                raise TypeError('Only lists are accepted for: {}'.format(value))

            setattr(self, key, value)
