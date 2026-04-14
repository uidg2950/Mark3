#!/usr/bin/python
# *****************************************************************************
# *
# *  (c) 2016 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename:     build_report_ctp.py
# *
# *  Description:  This python provides the classed needed to create a
# *                email_notification document
# *
# *****************************************************************************
import os

from cmlib.documents.build_report_otp import OTPEmailDocument


class CTPEmailDocument(OTPEmailDocument):
    """

    """

    def __init__(self, aFileTemplate, aBaseline, aRelease, aConfiguration, aStoreSharePoint=True):
        """

        :param aFileTemplate:
        :param aBaseline:
        :param aRelease:
        :param aConfiguration:
        :param aStoreSharePoint:
        """
        super(CTPEmailDocument, self).__init__(aFileTemplate, aBaseline, aRelease, aConfiguration, aStoreSharePoint)

        # Extend the capabilities to take ctp_summary
        self.iSections.update({'ctp_summary': True})

        # We don't run KW on this integration, remove it by setting it to False
        self.iSections.update({'klocwork_summary': False})

    def add_ctp_summary(self):
        """Feeds from a pre-generated HTML page and attach its content to the email

        :return:
        """
        ctp_summary_path = "{docdir}/{release}/{baseline}/{baseline}_CTP_SUMMARY.html".format(docdir=self.docdir,
                                                                                              release=self.release_id,
                                                                                              baseline=self.baseline_name)
        ctp_summary_path = os.path.normpath(ctp_summary_path)

        print("Trying to read from {}".format(ctp_summary_path))
        if os.path.exists(ctp_summary_path):
            with open(ctp_summary_path) as ctp_summary_path:
                klocwork_content = ctp_summary_path.read()

            klocwork_text = r"""
                        <ul style="list-style-type:none">
                            <li>
                                <div style="width:90%"> {0} </div>
                            </li>
                        </ul>"""
            klocwork_text = klocwork_text.format(klocwork_content)
            self.insert_text(self.cm_insertion_klocwork, klocwork_text)
        else:
            print("No source file for ctp summary found at: {0}".format(ctp_summary_path))
