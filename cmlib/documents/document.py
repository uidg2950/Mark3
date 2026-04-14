#!/usr/bin/python
# ******************************************************************************
# *
# *   (c) 2013-2014 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:     document.py
# *
# *   Description:  This python provides the classed needed to create a
# *                 document object
# *
# *   Revision History:
# *
# *   CR#    Author           Date          Description of Change(s)
# *   -----  -------------    ----------    -----------------------------------
# *          A. Quintero      11/07/2014    init version
# *          A. Quintero      01/16/2015    adding insert_text function
# *          A. Quintero      02/05/2015    adding save_template_publisher for jenkins html_publisher
# *          A. Quintero      04/08/2015    removing save_template_publisher
# *          A. Quintero      05/12/2015    adding clock image
# *          A. Quintero      08/11/2015    adding search image
# *          A. Quintero      08/28/2015    adding go-down-red image
# *          A. Quintero      09/10/2015    ADD jenkins-cool image
# *   2734   A. quintero      12/17/2018    TVIP release area in SP shows empty or non-relevant results
# *****************************************************************************
import os
import codecs
import datetime

from cmlib.util import util
from cmlib.util import sanitize
from cmlib.util.util import createdir


class Document:

    title_insert_point = "<!-- CM_TITLE_INSERT_POINT -->"
    table_insert_point = "<!-- CM_TABLE_INSERT_POINT -->"
    cm_insertion_header = '<!-- CM_HEADER_INSERT_POINT -->'
    cm_footer_insert_point = '<!-- CM_FOOTER_INSERT_POINT -->'
    cm_signature_insert_point = '<!-- CM_SIGNATURE_INSERT_POINT -->'

    wiki_symbols = {
        'table_start': '{| class="wikitable"',
        'table_start_sortable': '{| class="wikitable sortable collapsible"',
        'table_end': '|}',
        'tr': '|-',
        'th': '!',
        'td': '|',
        'caption': '|+'
    }

    try:
        buidir = os.environ['BUIDIR']
        scrdir = os.environ['SCRDIR']
        docdir = os.environ['DOCDIR']
    except KeyError:
        raise BaseException("ERROR: environment not set")

    def __init__(self, aFileTemplate, aTitle=None, aInsertFooter=True, aInsertSignature=False):
        """Constructor used for html documents requiring headers
        """
        self.encoding = "cp1252"
        self.is_odd = False
        self.iInsertFooter = aInsertFooter
        self.iInsertSignature = aInsertSignature
        self.iFileTemplate = aFileTemplate
        self.aFileName = ""

        # Image related
        self.pubsrv = util.publish_url
        self.pubdir = r'{0}/documents'.format(self.pubsrv)
        self.imgdir = r'{}/images'.format(self.docdir)

        images = {
            'clipboard': r'{0}/16x16/clipboard.png'.format(self.imgdir),
            'clock': r'{0}/16x16/clock.png'.format(self.imgdir),
            'computer': r'{0}/16x16/computer.png'.format(self.imgdir),
            'edit': r'{0}/16x16/edit-select-all.png'.format(self.imgdir),
            'error': r'{0}/16x16/error.png'.format(self.imgdir),
            'folder': r'{0}/16x16/folder.png'.format(self.imgdir),
            'gear2': r'{0}/16x16/gear2.png'.format(self.imgdir),
            'go-down': r'{0}/16x16/go-down.png'.format(self.imgdir),
            'go-down-red': r'{0}/16x16/go-down-red.png'.format(self.imgdir),
            'go-up': r'{0}/16x16/go-up.png'.format(self.imgdir),
            'help': r'{0}/16x16/help.png'.format(self.imgdir),
            'jenkins': r'{0}/jenkins.png'.format(self.imgdir),
            'jenkins-cool': r'{0}/jenkins-cool.png'.format(self.imgdir),
            'notepad': r'{0}/16x16/notepad.png'.format(self.imgdir),
            'package': r'{0}/16x16/package.png'.format(self.imgdir),
            'plugin': r'{0}/16x16/plugin.png'.format(self.imgdir),
            'rage': r'{0}/rage.png'.format(self.imgdir),
            'search': r'{0}/16x16/search.png'.format(self.imgdir),
            'setting': r'{0}/16x16/setting.png'.format(self.imgdir),
            'terminal': r'{0}/16x16/terminal.png'.format(self.imgdir),
            'text': r'{0}/16x16/text.png'.format(self.imgdir),
            'title': r'{0}/title.png'.format(self.imgdir),
            'warning': r'{0}/16x16/warning.png'.format(self.imgdir),
        }

        # Normalize the paths
        self.images = {k: os.path.normpath(path) for k, path in images.items()}

        temp_txt = self.get_template_txt(self.iFileTemplate)
        self.iLoadedTemplate = temp_txt.splitlines()

        # Inserts title
        self.iTitle = "GENERIC REPORT" if aTitle is None else aTitle
        insertion_pos = self.iLoadedTemplate.index(self.title_insert_point)
        self.iLoadedTemplate[insertion_pos] = "{0}".format(aTitle)

        if self.iInsertFooter:
            self.add_footer()

        if self.iInsertSignature:
            self.add_signature()

        # after insert table is called
        self.html_results = ''

    def get_template_txt(self, aFileName):
        """

        :param aFileName:
        :return:
        """
        print("INFO: [get_template_txt] Opening {0}".format(aFileName))
        config_src = codecs.open(aFileName, "r", self.encoding)
        config_txt = config_src.read()
        config_src.close()
        return config_txt

    # save_template
    #  reads html from template file
    #
    def save_template(self, aFileName):

        createdir(os.path.dirname(aFileName))

        line_ending = "\r\n"
        with codecs.open(aFileName, "w+", self.encoding, 'ignore') as file_target:
            for line in self.iLoadedTemplate:
                file_target.write(line + line_ending)

        self.aFileName = aFileName
        publish_location = self.aFileName.replace(self.docdir, self.pubdir)
        publish_location = publish_location.replace('\\', '/')  # TODO: add validation [if 'http' in publish_location]
        print("INFO: Document saved to: {0}".format(publish_location))
        return self.aFileName

    def get_filename(self):
        if self.aFileName is None:
            print("WARNING: File has not being created yet!")

        return self.aFileName

    def insert_text(self, insertion_tag, insertion_text):
        """

        :rtype : None
        """
        if insertion_tag is None:
            print("insertion_tag cannot be None")
        else:
            insertion_pos = self.iLoadedTemplate.index(insertion_tag) + 1
            self.iLoadedTemplate.insert(insertion_pos, insertion_text)

    def add_disclaimer(self):
        insertion_point = '<!-- CM_DISCLAIMER_INSERT_POINT -->'
        disclaimer_txt = r"""
            <table border="0" width="100%" cellpadding="0" cellspacing="0" bgcolor="2a2e36">
               <tr>
                  <td align="center" style="background-color: #f4f4f4; background-size: cover; background-position: top center; background-repeat: no-repeat;">
                     <div class="content">
                        <div class="container half">
                           <i>This is an automated mail notification and has been delivered from a send-only address.</i>
                        </div>
                        <div class="container half">
                           <img src="{title}" alt="Jenkins Disclaimer" height="50px" align="center" />
                        </div>
                     </div>
                  </td>
               </tr>
            </table>"""
        disclaimer_txt = disclaimer_txt.format(title=self.images['title'])

        self.insert_text(insertion_point, disclaimer_txt)

    def add_signature(self):
        signature_text = r"""
        <div class="content">
            <div class="container half">
                <p>
                    ________________________________________________ <br />
                    Best regards / Mit Freundlichen Gr&uuml;&szlig;en/ Saludos cordiales <br />

                    <br />
                    <p>Sent by: Jenkins Automation User </p>
                    <p>
                        <i>Please do not reply to this message, contact Release_Tracking instead</i>
                    </p>
                    Web:
                    <a href="www.continental-corporation.com">
                        www.continental-corporation.com
                    </a>
                </p>
            </div>
        """
        self.insert_text(self.cm_signature_insert_point, signature_text)

    def add_footer(self):
        now = datetime.datetime.now()
        footer_text = r"""
            <div class="container half">
                <p align="right">
                    Page generated: <i>{0}</i>
                </p>
            </div>
        </div>"""
        footer_text = footer_text.format(now.strftime("%b %d, %Y %H:%M:%S"))
        self.insert_text(self.cm_footer_insert_point, footer_text)


class BuildDocument(Document):
    def __init__(self, aFileTemplate, aRelease, aBaseline, aTitle=None, aInsertFooter=False, aInsertSignature= False):
        super(BuildDocument, self).__init__(aFileTemplate, aTitle, aInsertFooter, aInsertSignature)

        self.release_id = sanitize.sanitizeString(aRelease).split('/')[0]
        self.release_dir = os.path.join(self.docdir, self.release_id)

        self.baseline_name = sanitize.sanitizeString(aBaseline)
        self.baseline_dir = os.path.join(self.release_dir, self.baseline_name)
        self.baseline_dir = os.path.normpath(self.baseline_dir)

        self.iBuildPublishBase = '{0}/{release}/{baseline}'.format(self.pubdir, release=self.release_id, baseline=self.baseline_name)

    def add_title(self):
        title_text = r"""
            <div id="header"
                style="width: 100%; vertical-align: middle">
                <h4>
                    <b>{0}</b>
                </h4>
            </div>"""
        title_text = title_text.format(self.iTitle)
        self.insert_text(self.cm_insertion_header, title_text)
