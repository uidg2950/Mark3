#!/usr/bin/python
# ***********************************************************************************************
# *
# *   (c) 2017 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:     structures.py
# *
# *   Description:  This python file provides the classes needed to hold gerrit information
# *
# *   Revision History:
# *
# *   CQ#    Author           Date          Description of Change(s)
# *   -----  -------------    ----------    ------------------------------------------
# *          J. De la Fuente  01/16/2017    init version. Based on jira structures.py
# ***********************************************************************************************
import time
from cmlib.util import util

class review:
   """Class to manage reviews from gerrit server"""
   def __init__(self, aReview):
      self.review = aReview
      self.review_url = '/'.join([util.gerrit_url,str(self.review._number)])
      self.review_created = time.strptime(aReview.created[:26],'%Y-%m-%d %H:%M:%S.%f')
      self.review_updated = time.strptime(aReview.updated[:26],'%Y-%m-%d %H:%M:%S.%f')
      self.review_owner_id = aReview.owner._account_id
      self.review_owner_name = ""
      self.review_owner_email = ""
      try:
         #optional
         print("moreChanges: {}.".format(aReview._more_changes))
         self.more_changes = aReview._more_changes
      except (KeyError,AttributeError):
         self.more_changes = False

   def debug_decoded_review(self):
      util.debug('Review number: {number}'.format(number=self.review._number))
      util.debug('Review url: {url}'.format(url=self.review_url))
      util.debug('Subject: {subject}'.format(subject=self.review.subject))
      util.debug('Project: {project}'.format(project=self.review.project))
      util.debug('Branch: {branch}'.format(branch=self.review.branch))
      util.debug('Status: {status}'.format(status=self.review.status))
      util.debug('Created: {created}'.format(created=time.strftime('%Y-%m-%d %H:%M:%S', self.review_created)))
      util.debug('Last updated on: {lastUpdated}'.format(lastUpdated=time.strftime('%Y-%m-%d %H:%M:%S', self.review.updated)))
      util.debug('Owner id: {}'.format(self.review_owner_id))
      util.debug('Owner name: {name}'.format(name=self.review_owner_name)) if self.review_owner_name else util.debug('Owner name: None')
      util.debug('Owner email: {email}'.format(email=self.review_owner_email)) if self.review_owner_email else util.debug('Owner email: None')

   def get_review(self):
      result = [self.review._number,self.review_url, self.review.subject, self.review.project,
                self.review.branch,self.review.status, time.strftime('%Y-%m-%d %H:%M:%S', self.review_created),
                time.strftime('%Y-%m-%d %H:%M:%S', self.review_updated), self.review_owner_name,
                self.review_owner_email]
      return result

   def get_review_str(self):
      result = str(self.review._number) + ", " + self.review_url + ", \"" + self.review.subject + "\", " + self.review.project + ", "
      result += self.review.branch + ", " + self.review.status + ", \"" + time.strftime('%Y-%m-%d %H:%M:%S', self.review_created) + "\", \""
      result += time.strftime('%Y-%m-%d %H:%M:%S', self.review_updated) + "\", \"" + self.review_owner_name + "\", \""
      result += self.review_owner_email + "\""
      return result

   def get_owner_email(self):
       return self.review_owner_email

   def set_owner_email(self,anOwnerEmail):
       self.review_owner_email = anOwnerEmail

   def set_owner_name(self,anOwnerName):
       self.review_owner_name = anOwnerName

   def get_more_changes(self):
       return self.more_changes
# End class review
