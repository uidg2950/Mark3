#!/usr/bin/python
# ******************************************************************************
# *
# *   (c) 2013-2015 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:     metrics.py
# *
# *   Description:
# *
# *   Revision History:
# *
# *   CQ#    Author           Date          Description of Change(s)
# *   -----  -------------    ----------    ------------------------------------
# *          A. Quintero      01/28/2015    init version
# *          A. Quintero      04/15/2015    parsing and injecting metrics
# *          A. Quintero      05/11/2015    new class for etp and otp metrics
# *          A. Quintero      08/28/2015    using a new red down arrow image
# ******************************************************************************
import os
import codecs
from urllib.parse import urlparse

from cmlib.documents.document import BuildDocument
from cmlib.jenkins.job_config import JenkinsJobConfig
from cmlib.jenkins.query import JenkinsAPI
from cmlib.util import util


class MetricsDocument(BuildDocument):
    def __init__(self, aFileTemplate, aRelease, aBaseline, build_log, a_title, aInsertFooter, aInsertSignature):
        """

        :type self: object
        """
        if not a_title:
            a_title = "METRICS report for {0}".format(aBaseline)

        super(MetricsDocument, self).__init__(aFileTemplate, aRelease, aBaseline, a_title, aInsertFooter, aInsertSignature)

        self.insertion_point = '<!-- CM_TABLE_INSERT_POINT -->'
        self.go_up = r"""<img src="{0}" />""".format(self.images['go-up'])
        self.go_down = r"""<img src="{0}" />""".format(self.images['go-down-red'])

        # If a job is to be read we need to initialize the jenkins_query
        self.jenkins_query = JenkinsAPI(initialize=True)
        self.build_log = self.open_build_log(build_log)
        self.build_number = urlparse(build_log).path.split('/')[-2]
        job_name = urlparse(build_log).path.split('/')[-3]
        self.job_config = JenkinsJobConfig(job_name, self.jenkins_query)
        self.build_info = self.job_config.get_build_info(self.build_number, extended=True)
        self.build_time = self.build_info.get('duration', -1)
        self.build_estimated_time = self.build_info.get('estimatedDuration', -1)

    def open_build_log(self, aBuildLog):
        build_log_txt = ""

        if "https://" or "http://" in aBuildLog:
            print("INFO: Fetching {0}".format(aBuildLog))
            build_log_txt = self.jenkins_query.get_plain_file(url=aBuildLog)
        else:
            # It's a local source
            with codecs.open(aBuildLog, "r", self.encoding) as build_log_src:
                build_log_txt = build_log_src.read()

        return build_log_txt

    def save_template(self, document_dir):
        """

        :param document_dir:
        :return:
        """
        # Sanitize the inputs
        docdir = document_dir.strip()
        release = self.release_id
        baseline = self.baseline_name

        # if it's a new baseline, prepare the directory
        release_dir = os.path.join(docdir, release)
        util.createdir(release_dir)

        baseline_dir = os.path.join(release_dir, baseline)
        util.createdir(baseline_dir)

        # Create the full path and save it
        aFileName = os.path.join(baseline_dir, r"{0}_METRICS.html".format(baseline))

        return BuildDocument.save_template(self, aFileName)

    def get_arrow(self, metric):
        if metric is None or metric == 0:
            return ""
        else:
            if metric > 0:
                return self.go_up
            elif metric < 0:
                return self.go_down

    def base_doc_dir(self, aBaseline):
        return os.path.join(self.docdir, self.release_id, aBaseline)