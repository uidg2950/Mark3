#!/usr/bin/python
# **-***************************************************************************
# *
# *   (c) 2013-2014 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:     build_report_etp.py
# *
# *   Description:  This python provides the classed needed to create a
# *                 email_notification document
# *
# *   Revision History:
# *
# *   CQ#    Author           Date          Description of Change(s)
# *   -----  -------------    ----------    -----------------------------------
# *          A. Quintero      03/23/2015    init version
# *          A. Quintero      03/26/2015    Removing '3.%20Execution' from base_link
# *          A. Quintero      04/08/2015    Adding Internal and Public scopes
# **********************************************************************************
import os

from cmlib.documents.build_report import EmailDocument
from cmlib.util import shared_drive


class ETPEmailDocument(EmailDocument):
    def __init__(self, aFileTemplate, aBaseline, aRelease, aConfiguration, aStoreSharePoint=True):
        super(ETPEmailDocument, self).__init__(aFileTemplate, aBaseline, aRelease, aConfiguration, aStoreSharePoint)

    def add_artifacts(self):
        if self.iStoreSharePoint:
            rel_scope = 'Internal' if self.release_id in self.internal_releases else 'Public'
            base_link = r'https://cws3.conti.de/content/11000788/Project%20Documents/Releases/{0}'.format(rel_scope)
            base_link_val = r'https://cws3.conti.de/content/11000788/Project Documents/Releases/{0}'.format(rel_scope)

            build_binaries_ref = "{2}/{1}/{0}/{0}.7z".format(self.baseline_name, self.release_id, base_link)
            build_binaries_val = "{0}.7z".format(self.baseline_name)
        else:
            build_binaries_ref = self.iBuildFilesUrl
            build_binaries_val = self.iBuildFilesUrl

        buildfilesurl = self.iBuildFilesUrl.replace(r'\\{}'.format(shared_drive), self.pubsrv)

        artifacts_text = r"""
        <div class="content">
            <div class="container">
                <h2>ARTIFACTS GENERATED:</h2>
                <ul style="list-style-type:none">
                    <li>
                        <div style="overflow: hidden">
                            <div style="float:left;width:200px">
                                <img src="{terminal}" alt="Build Log" /> BUILD LOG:
                            </div>
                            <div style="float:left">
                                <a href="{buildlogurl}">{buildlogurl}</a>
                            </div>
                        </div>
                    </li>
                    <li>
                        <div style="overflow: hidden">
                            <div style="float:left;width:200px">
                                <img src="{folder}" alt="Build Files" /> BUILD FILES:
                            </div>
                            <div style="float:left">
                                <a href="{buildfilesurl}">{buildfilesurl}</a>
                            </div>
                        </div>
                    </li>
                    <li>
                        <div style="overflow: hidden">
                            <div style="float:left;width:200px">
                                <img src="{package}" alt="Build Binaries" /> BUILD BINARIES:
                            </div>
                            <div style="float:left">
                                <a href="{build_binaries_ref}">
                                    {build_binaries_val}
                                </a>
                            </div>
                        </div>
                    </li>
                </ul>
            </div>
        </div>
        """
        artifacts_text = artifacts_text.format(docdir=self.docdir, baseline=self.baseline_name, release=self.release_id,
                                               buildlogurl=self.iBuildLogUrl, buildfilesurl=buildfilesurl,
                                               publish=self.pubdir,
                                               build_binaries_ref=build_binaries_ref,
                                               build_binaries_val=build_binaries_val,
                                               terminal=self.images['terminal'], folder=self.images['folder'],
                                               text=self.images['text'], package=self.images['package'])

        self.insert_text(self.cm_insertion_artifacts, artifacts_text)

    def add_warnings(self):
        base_path = os.path.join(self.docdir, self.release_id, self.baseline_name)

        warnings_path = os.path.join(base_path, "build_warnings.txt")
        errors_path = os.path.join(base_path, "build_errors.txt")

        if not os.path.exists(warnings_path):
            warnings_path = os.path.join(base_path, "{}_warnings.log".format(self.baseline_name))

        if os.path.isfile(warnings_path):
            warnings_text = r"""
        <div class="content">
            <div class="container">
                    <h2>WARNINGS:</h2>
                    <ol style="list-style-type:none">
                        {0}
                    </ol>
            </div>
        </div>        
            """

            warnings_lines = []
            with open(warnings_path) as warnings_doc:
                print("parsing admonition: {0}".format(warnings_path))
                warnings_lines = warnings_doc.read().splitlines()

            if warnings_lines:
                list_format = '<li><font color="orange"> {} </font></li>'
                warnings_lines = [list_format.format(warning.split(']')[-1])for warning in warnings_lines]
                warnings_lines = '\n'.join(warnings_lines)

                warnings_text = warnings_text.format(warnings_lines)
                self.insert_text(self.cm_insertion_warnings, warnings_text)
            else:
                print("No warning information available")
        else:
            print("No source file for warnings, missing: {0}".format(warnings_path))

        # ERRORS section
        if os.path.isfile(errors_path):
            errors_text = r"""
        <div class="content">
            <div class="container">
                    <h2>ERRORS:</h2>
                    <ol style="list-style-type:none">
                        {0}
                    </ol>
            </div>
        </div>    
            """

            with open(errors_path) as errors_doc:
                print("parsing errors: {0}".format(errors_path))
                errors_lines = errors_doc.read().splitlines()

            if errors_lines:
                list_format = '<li><font color="red"> {} </font></li>'
                errors_lines = [list_format.format(error.split(']')[-1]) for error in errors_lines]
                errors_lines = '\n'.join(errors_lines)

                errors_text = errors_text.format(errors_lines)
                self.insert_text(self.cm_insertion_warnings, errors_text)
            else:
                print('No error information available')
        else:
            print(
                "No source file for warnings, missing: {0}".format(warnings_path))
