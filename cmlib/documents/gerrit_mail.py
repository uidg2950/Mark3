#!/usr/bin/python
# ******************************************************************************
# *
# *   (c) 2013-2014 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:     gerrit_mail.py
# *
# *   Description:  This python provides the classed needed to create a
# *                 gerrit document object
# *
# *   Revision History:
# *
# *   CR#    Author           Date          Description of Change(s)
# *   -----  -------------    ----------    -----------------------------------
# *          J De la Fuente   01/19/2017    init version# *****************************************************************************
import os

from cmlib.documents.document import Document


class GerritDocument(Document):

    def __init__(self,aTitle=None,aInsertFooter=False,aInsertSignature=True):
        template = r'cmlib/documents/email_template.html'
        super(GerritDocument, self).__init__(template, aTitle, aInsertFooter, aInsertSignature)

        self.add_body()

    def add_body(self):
        body_insert_point = "<!-- CM_INSERTION_NOTES -->"
        body_text = r"""
                <p>
                    <font size=3D"2" face=3D"sans-serif">Hi all,</font>
                    <br>
                    <br>
                    <font size=3D"2" face=3D"sans-serif">
                        If you are in the &quot;To:&quot;
                        line of this email, you have a review on the attached
                        list that has been open long.
                    </font>
                    <br>
                    <br>
                    <font size=3D"2" face=3D"sans-serif">
                        Please work to close them out as soon as possible
                    </font>
                    <br>
                    <br>
                </p>
        """

        self.insert_text(body_insert_point,body_text)

    def save_template(self, aDocumentDir, aTitle) -> str:
        """

            :rtype : str
            """
        # Sanitize the inputs
        docdir = aDocumentDir.strip()
        title = aTitle.strip()

        reports_dir = os.path.join(docdir,'gerrit_reports')

        aFileName = os.path.join(reports_dir,r"{0}_MAIL.html".format(title))

        return Document.save_template(self, aFileName)
