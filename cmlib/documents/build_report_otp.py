#!/usr/bin/python
# *****************************************************************************
# *
# *  (c) 2016 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename:     build_report_otp.py
# *
# *  Description:  This python provides the classed needed to create a
# *                email_notification document
# *
# *   Revision History:
# *
# *  CR#    Author           Date          Description of Change(s)
# *  -----  -------------    ----------    ------------------------------------
# *         A. Quintero      03/23/2015    init version;
# *         A. Quintero      08/12/2015    init Adding bullseyebuildurl path
# *         D. Delgado       02/15/2016    Adding api_diff.html
# *         A. Quintero      02/15/2016    Add filename to the errors
# *         A. Quintero      02/16/2016    Verify http status
# *****************************************************************************
import codecs
import operator
import os
import re
import urllib.request

from cmlib.jenkins.query import JenkinsAPI
from cmlib.util import util
from cmlib.documents.build_report import EmailDocument
from cmlib.documents.build_report import generate_artifact_template

# Check if cp1252 works
encoding = 'cp1252' if os.name == 'nt' else 'utf-8'

class OTPEmailDocument(EmailDocument):
    def __init__(self, aFileTemplate, aBaseline, aRelease, aConfiguration, aStoreSharePoint=True):
        super(OTPEmailDocument, self).__init__(aFileTemplate, aBaseline, aRelease, aConfiguration, aStoreSharePoint)

    def add_warnings(self):
        build_error_filename = 'build_errors.txt'
        build_warning_filename = 'build_warnings.txt'

        errors_path = os.path.join(self.docdir, self.release_id, self.baseline_name, build_error_filename)
        warnings_path = os.path.join(self.docdir, self.release_id, self.baseline_name, build_warning_filename)

        # Start with warnings
        warning_list = []
        warning_groups = dict()
        warning_text = ""

        list_ul = '<ul>{}</ul>'
        list_ol = '<ol type="1">{}</ol>'

        if os.path.exists(warnings_path):
            with codecs.open(warnings_path, "r", encoding, 'ignore') as warnings_file:
                warning_text = warnings_file.read()
                for warning_line in warning_text.splitlines():
                    warning = re.search(r'[/\\][\w\-./\\]+', warning_line)
                    if warning:
                        warning_filename = warning.group(0)
                        warning_filename = os.path.basename(warning_filename)
                        warning_filename = re.split('(-|install|all)', warning_filename)
                        warning_filename = warning_filename[0].strip('-')

                        warning_count = warning_groups.get(warning_filename, 0) + 1
                        warning_groups.update({warning_filename: warning_count})
                    else:
                        print('No match found for {}'.format(warning_line))
        else:
            print('No warnings file exists on {}'.format(warnings_path))

        for key, c in sorted(warning_groups.items(), key=operator.itemgetter(1)):
            warning_prefix = '<span style="padding-left:10px;">{pack} [{count}]</span>'
            warning_prefix = warning_prefix.format(pack=key, count=c)

            warning_list.append(warning_prefix)

        warning_ul = list_ul.format('\n'.join(li for li in warning_list))

        # Now we look for errors
        error_list = []
        error_groups = dict()
        error_text = ""

        if os.path.exists(errors_path):
            with codecs.open(errors_path, "r", encoding, 'ignore') as errors_file:
                error_text = errors_file.read()
                for error_line in error_text.splitlines():
                    error_match = re.search(r'''
                                            (.+?)       # match filename
                                            :+?         # match separator ':'
                                            (.+)        # match error text
                                            ''', error_line, re.VERBOSE)
                    error_filename, error_content = error_match.groups()

                    error_filename = re.search(r'[/\\][\w\-./\\]+', error_filename)
                    error_filename = error_filename.group(0)
                    error_filename = os.path.basename(error_filename)
                    error_filename = re.split('(install|all)', error_filename)
                    error_filename = ''.join(error_filename[:-1]) if len(error_filename) > 1 else error_filename[-1]

                    error_count = error_groups.get(error_filename, 0) + 1
                    error_groups.update({error_filename: error_count})

                    error_content = error_content.strip()
                    error_prefix = '<b>[{0}]</b>{1:>5}'.format(error_filename, '{}')
                    error_prefix = error_prefix.replace(' ', util.NBSP)
                    error_prefix = error_prefix.format(error_content)

                    error_list.append(error_prefix)
        else:
            print('No errors file exists on {}'.format(warnings_path))

        error_list = ['<li>{}</li>'.format(e) for e in error_list]
        error_ol = list_ol.format('\n'.join(li for li in error_list))

        # Craft the urls even if they are not valid
        build_warning_url = os.path.join(self.iBuildPublishBase, build_warning_filename)
        build_error_url = os.path.join(self.iBuildPublishBase, build_error_filename)

        if warning_text:
            total_warnings = len(warning_text.splitlines())
        else:
            total_warnings = -1
            build_warning_filename = "Not available"

        if error_text:
            total_errors = len(error_text.splitlines())
        else:
            total_errors = -1
            build_error_filename = "Not available"

        artifacts_text = r"""
        <div class="content">
        <div class="container">
           <h2>WARNINGS and ERRORS:</h2>
        </div>
        <ul style="list-style-type:none">
           <div class="container half">
              <li>
                 <img src="{error}" alt="Errors" /> ERRORS ({total_errors}):
                 <a href="{build_error_url}">
                 {build_error_filename}
                 </a>
                 {error_ol}
              </li>
           </div>
           <div class="container half">
              <li>
                 <img src="{warning}" alt="Warnings" /> WARNINGS ({total_warnings}):
                 <a href="{build_warning_url}">
                 {build_warning_filename}
                 </a>
                 {warning_ul}
              </li>
           </div>
        </ul>
        </div>
        """
        artifacts_text = artifacts_text.format(total_warnings=total_warnings,
                                               total_errors=total_errors,
                                               build_error_url=build_error_url,
                                               build_warning_url=build_warning_url,
                                               build_error_filename=build_error_filename,
                                               build_warning_filename=build_warning_filename,
                                               text=self.images['text'],
                                               error=self.images['error'],
                                               warning=self.images['warning'],
                                               error_ol=error_ol,
                                               warning_ul=warning_ul)
        self.insert_text(self.cm_insertion_warnings, artifacts_text)

    def add_artifacts(self):
        """

        :return:
        """

        # TODO: this should be a variable instead of a fixed path
        build_files_url = '/'.join([self.pubsrv, 'builds', 'DSU'])

        # append the jobname
        jobname = os.path.basename(self.iBuildFilesUrl)

        # Final publish directory
        publish_files_url = '/'.join([build_files_url, jobname])

        skd_build_url = '/'.join([build_files_url, 'sdk'])
        skd_publish_url = '/'.join([publish_files_url, 'sdk'])

        update_build_publish_url = '/'.join([build_files_url, 'update_package'])
        update_package_publish_url = '/'.join([publish_files_url, 'update_package'])

        doxygen_publish_url = r'{}/docs/telematics'.format(self.iBuildPublishBase)
        api_diff_publish_url = r'{}/docs/api_diff.html'.format(self.iBuildPublishBase)

        artifacts_list = [
            {'title': 'BUILD LOG', 'build_ref': self.iBuildLogUrl, 'publish_ref': self.iBuildLogUrl, 'image': self.images['terminal']},
            {'title': 'GOOGLE TEST COBERTURA', 'build_ref': self.iBuildTestUrl, 'publish_ref': self.iBuildTestUrl, 'image': self.images['terminal']},
            {'title': 'BUILD FILES', 'build_ref': build_files_url, 'publish_ref': publish_files_url, 'image': self.images['folder']},
            {'title': 'UPDATE FILES', 'build_ref': update_build_publish_url, 'publish_ref': update_package_publish_url, 'image': self.images['folder']},
            {'title': 'SDK', 'build_ref': skd_build_url, 'publish_ref': skd_publish_url, 'image': self.images['computer']},
            {'title': 'DOXYGEN', 'build_ref': doxygen_publish_url, 'publish_ref': doxygen_publish_url, 'image': self.images['help']},
            {'title': 'API DIFF', 'build_ref': api_diff_publish_url, 'publish_ref': api_diff_publish_url, 'image': self.images['help']}
        ]

        reachable_artifacts_list = []
        # We need jenkins_query url opener to get the Jenkins-Crumb and authentication tokens in case
        # the url is not open to Anonymous users
        with JenkinsAPI(initialize=False) as jenkins_query:
            for artifact in artifacts_list:
                test_url = artifact['build_ref']
                try:
                    util.debug('Checking for: {}'.format(test_url))
                    urllib.request.urlopen(test_url)
                    reachable_artifacts_list.append(artifact)
                except urllib.error.HTTPError:
                    print('URL not reachable: {}'.format(test_url))

        artifacts_list_txt = '\n'.join(generate_artifact_template(artifact) for artifact in reachable_artifacts_list)

        artifacts_text = r"""
        <div class="content">
            <div class="container">
                <h2>ARTIFACTS GENERATED:</h2>
                <ul style="list-style-type:none">
                    {artifacts_list_txt}
                </ul>
            </div>
        </div>
        """.format(artifacts_list_txt=artifacts_list_txt)

        self.insert_text(self.cm_insertion_artifacts, artifacts_text)
