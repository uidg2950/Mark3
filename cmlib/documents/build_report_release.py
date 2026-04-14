#!/usr/bin/python
# **-***************************************************************************
# *
# *   (c) 2016 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:     build_report_otp.py
# *
# *   Description:  This python provides the classed needed to create a
# *                 email_notification document
# *
# *   Revision History:
# *
# *   CQ#    Author           Date          Description of Change(s)
# *   -----  -------------    ----------    -----------------------------------
# *          A. Quintero      03/23/2015    init version;
# *          A. Quintero      04/08/2015    Changing SP address
# *          A. Quintero      02/11/2016    RH850 only for tvip releases
# ******************************************************************************

from cmlib.documents.build_report import EmailDocument

class ReleaseEmailDocument(EmailDocument):

    def __init__(self, aFileTemplate, aBaseline, aRelease, aConfiguration, aStoreSharePoint= True):
        super(ReleaseEmailDocument, self).__init__(aFileTemplate, aBaseline, aRelease, aConfiguration, aStoreSharePoint)

    def create_document(self, aBuildNotes, aBuildLogUrl, aBuildFilesUrl) -> None:
        """
        :rtype : None
        """
        self.iBuildNotes = aBuildNotes
        self.iBuildLogUrl = aBuildLogUrl
        self.iBuildFilesUrl = aBuildFilesUrl
        self.iColor = '#307300' if self.iConfiguration != 'failed' else '#FFFFFF'
        self.iBgColor = '#62EC00' if self.iConfiguration != 'failed' else '#F03333'
        self.iStatus = 'build, failed' if self.iConfiguration == 'failed' else 'build'

        for section, value in self.iSections.items():
            if value:
                print("Adding section: {0}".format(section))
                try:
                    getattr(self, "add_%s" % section)()
                except AttributeError:
                    raise AttributeError("add_[{}] method not found, would you mind adding it?".format(section))
            else:
                print("Skip  section: {0}".format(section))

    def add_release(self):
        # this method  has can be broken into several other methods...
        insertion_point = '<!-- CM_RELEASE_INSERT_POINT -->'
        rel_scope = 'Internal' if self.release_id in self.internal_releases else 'Public'
        escaped_release = self.release_id.replace('_', ' ') if self.release_id.lower() == 'etp_plus' else self.release_id
        share_point_link = r'https://cws3.conti.de/content/11000788/Project Documents/Releases/{0}/{1}/{2}'
        share_point_link = share_point_link.format(rel_scope, escaped_release, self.baseline_name)

        binaries = r"""
        <div class="content">
            <div class="container">
                <li>
                    <div style="overflow: hidden">
                        <div style="float:left;width:200px">
                            <img src="{0}" alt="Build binaries" /> BUILD BINARIES:
                        </div>
                        <div style="float:left">
                            <a href="{1}/{2}.7z">
                                {2}.7z
                            </a>
                        </div>
                    </div>
                </li>
            </div>
        </div>
        """

        kw_report = r"""
        <div class="content">
            <div class="container">
                <li>
                    <div style="overflow: hidden">
                        <div style="float:left;width:200px">
                            <img src="{0}" alt="KW report" />KW REPORT:
                        </div>
                        <div style="float:left">
                            <a href="{1}/{2}_KW_REPORT.pdf">
                                {2}_KW_REPORT.pdf
                            </a>
                        </div>
                    </div>
                </li>
            </div>
        </div>
        """

        build_config = r"""
        <div class="content">
            <div class="container">
                <li>
                    <div style="overflow: hidden">
                        <div style="float:left;width:200px">
                            <img src="{0}" alt="Build config" /> BUILD CONFIG:
                        </div>
                        <div style="float:left">
                            <a href="{1}/build_config.7z">
                                build_config.7z
                            </a>
                        </div>
                    </div>
                </li>
            </div>
        </div>
        """

        build_log = r"""
        <div class="content">
            <div class="container">
                <li>
                    <div style="overflow: hidden">
                        <div style="float:left;width:200px">
                            <img src="{0}" alt="Build Log" /> BUILD LOG:
                        </div>
                        <div style="float:left">
                            <a href="{1}/{2}_build.log">
                                {2}_build.log
                            </a>
                        </div>
                    </div>
                </li>
            </div>
        </div>
        """

        release_notes = r"""
        <div class="content">
            <div class="container">
                <li>
                    <div style="overflow: hidden">
                        <div style="float:left;width:200px">
                            <img src="{0}" alt="Release Notes" />RELEASE NOTES:
                        </div>
                        <div style="float:left">
                            <a href="{1}/{2}_RN.docx">
                                {2}_RN.docx
                            </a>
                        </div>
                    </div>
                </li>
            </div>
        </div>
        """

        release_text = r"""
        <div class="content">
            <div class="container">
                <h2>RELEASE INFO: </h2>
                <i>Find all available documentation in SharePoint:
                <a href="{0}">{0}</a></i>
                <br/>
                <ul style="list-style-type:none">
                    {1}
                    {2}
                    {3}
                    {4}
                    {5}
                </ul>
                {rh850}
                <br/>
            </div>
        </div>
        """
        rh850_text = r'''
        <div class="content">
            <div class="container">
                <br/>
                <i>Find all available RH80 documentation in SharePoint:
                <a href="{0}_RH850">{0}_RH850</a></i>
            </div>
        </div>'''

        binaries = binaries.format(self.images['package'], share_point_link, self.baseline_name, self.release_id)
        kw_report = kw_report.format(self.images['gear2'], share_point_link, self.baseline_name, self.release_id)
        build_config = build_config.format(self.images['plugin'], share_point_link, self.baseline_name, self.release_id)
        build_log = build_log.format(self.images['terminal'], share_point_link, self.baseline_name, self.release_id)
        release_notes = release_notes.format(self.images['notepad'], share_point_link, self.baseline_name, self.release_id)
        rh850 = rh850_text.format(share_point_link) if self.release_id.lower() == "tvip" else ''

        # temporal solution
        if self.release_id.lower() == "etp_plus":
            binaries = "<!-- SKIPPED -->"
            kw_report = "<!-- SKIPPED -->"
            build_log = "<!-- SKIPPED -->"
        elif self.release_id.lower() == "tvip" or self.release_id.lower() == "etp":
            build_config = "<!-- SKIPPED -->"

        metrics_text = release_text.format(share_point_link, binaries, kw_report, build_config, build_log, release_notes, rh850=rh850)
        self.insert_text(insertion_point, metrics_text)
