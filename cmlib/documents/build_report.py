#!/usr/bin/python
# **-***************************************************************************
# *
# *   (c) 2013-2014 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:     build_report.py
# *
# *   Description:  This python provides the classed needed to create a
# *                 email_notification document
# ******************************************************************************
import os
import re
import codecs
import urllib
import json

from cmlib.documents.document import BuildDocument
from cmlib.jenkins.query import JenkinsAPI
from cmlib.util import util
from cmlib.util.util import createdir

# Prepare environment
try:
    buidir = os.environ['BUIDIR']
    scrdir = os.environ['SCRDIR']
    docdir = os.environ['DOCDIR']
except KeyError:
    raise BaseException("ERROR: environment not set")

artifact_template = '''
        <div class="content">
               <div class="container">
                    <li>
                        <div style="overflow: hidden">
                            <div style="float:left;width:200px">
                                <img src="{image}" alt="Jenkins image" /> {title}:
                            </div>
                            <div style="float:left">
                                <a href="{ref}">{ref}</a>
                            </div>
                        </div>
                    </li>
               </div>
        </div>'''


def generate_artifact_template(artifact):
    build_ref = artifact['build_ref']
    image = artifact['image']
    publish_ref = artifact['publish_ref']
    title = artifact['title']
    artifact_row = ''

    if publish_ref.startswith('http'):
        try:
            # Anything but error is takes as success
            # TODO: check for target server as they use different authentication
            publish_ref = publish_ref.replace('\\', '/')
            if 'buic-scm' in publish_ref:
                # Do nothing
                artifact_row = artifact_template.format(title=title, ref=publish_ref, image=image)
            else:
                # Do a Jenkins query
                with JenkinsAPI(initialize=False) as jenkins_query:
                    query = jenkins_query.get_plain_file(publish_ref)
                    if query == 'Not Found':
                        util.debug("{}: {} not found".format(title, publish_ref))
                    else:
                        artifact_row = artifact_template.format(title=title, ref=publish_ref, image=image)
        except urllib.error.HTTPError:
            util.debug("{}: {} not reachable".format(title, publish_ref))
    elif os.path.exists(build_ref):
        artifact_row = artifact_template.format(title=title, ref=publish_ref, image=image)
    else:
        util.debug('{}: build_ref: {} not found'.format(title, build_ref))

    return artifact_row


class EmailDocument(BuildDocument):
    """ Handles Build Reports """
    cm_insertion_notes = '<!-- CM_INSERTION_NOTES -->'
    cm_insertion_tasks = '<!-- CM_INSERTION_TASKS -->'
    cm_insertion_title = '<!-- CM_INSERTION_TITLE -->'
    cm_insertion_metrics = '<!-- CM_INSERTION_METRICS -->'
    cm_insertion_klocwork = '<!-- CM_INSERTION_KLOCWORK -->'
    cm_insertion_warnings = '<!-- CM_INSERTION_WARNINGS -->'
    cm_insertion_artifacts = '<!-- CM_INSERTION_ARTIFACTS -->'
    cm_insertion_build_trend = '<!-- CM_INSERTION_BUILD_TREND -->'
    cm_insertion_documentation = '<!-- CM_INSERTION_DOCUMENTATION -->'

    def __init__(self, aFileTemplate, aBaseline, aRelease, aConfiguration, aStoreSharePoint=True):
        global config_node
        super(EmailDocument, self).__init__(aFileTemplate, aRelease, aBaseline, aInsertSignature=True)
        self.iConfiguration = aConfiguration
        self.iStoreSharePoint = aStoreSharePoint
        self.internal_releases = util.internal_releases
        self.iSections = {}
        self.iBuildNotes = ""
        self.iBuildLogUrl = ""
        self.iBuildTestUrl = ""
        self.iBuildFilesUrl = ""
        self.iStatus = ""
        self.iBgColor = ""
        self.iColor = ""

        parsing_config = aRelease.lower() if self.iConfiguration == "success" else self.iConfiguration

        email_config_file = util.find_path(util.cmlib_dir, 'email_config.json')
        email_config_file = os.path.realpath(email_config_file)
        print("Opening configuration from {0}".format(email_config_file))

        # Store configurations
        configurations = dict() # This one holds all releases configurations
        with open(email_config_file) as email_config:
            configurations = json.loads(email_config.read())
        configuration = parsing_config.lower() if parsing_config.lower() in configurations else 'default'
        print("Parsing [{0}] configuration".format(configuration))
        self.iSections = configurations[configuration]

    def create_document(self, aBuildNotes, aBuildLogUrl, aBuildFilesUrl) -> None:
        """
        :rtype : None
        """
        self.iBuildNotes = aBuildNotes
        self.iBuildFilesUrl = aBuildFilesUrl
        self.iBuildLogUrl = aBuildLogUrl if "console" in aBuildLogUrl else "{0}consoleFull".format(aBuildLogUrl)
        self.iBuildTestUrl = aBuildLogUrl if "console" in aBuildLogUrl else "{0}cobertura".format(aBuildLogUrl)
        self.iColor = '#307300' if self.iConfiguration != 'failed' else '#FFFFFF'
        self.iBgColor = '#62EC00' if self.iConfiguration != 'failed' else '#F03333'
        self.iStatus = 'build, failed' if self.iConfiguration == 'failed' else 'build'

        for section, value in self.iSections.items():
            if value:
                util.header3("Adding section: {0}".format(section))
                try:
                    getattr(self, "add_%s" % section)()
                except AttributeError as attribute_error:
                    print("add_{}() method not found, would you mind adding it?".format(section))
                    print(attribute_error)
                    exit(1)
            else:
                print("Skip  section: {0}".format(section))

    def add_title(self):
        title_text = r"""
            <table border="0" width="100%" cellpadding="0" cellspacing="0" bgcolor="2a2e36">
               <tr>
                  <td align="center" style="background-color: {3}; background-size: cover; background-position: top center; background-repeat: no-repeat;"
                     background="">
                     <div class="content">
                        <div class="container half">
                           <div class="jenkins-img"><img src="{0}" alt="Jenkins Image" height="152" width="110"></div>
                        </div>
                        <div class="container half">
                           <br>
                           <h1 style="line-height: 32px; margin: 0 auto; color: {4}; font-size: 28px">Baseline {2}: {1}</h1>
                        </div>
                     </div>
                  </td>
               </tr>
            </table>"""

        rage = self.images['rage'] if self.iConfiguration == 'failed' else self.images['jenkins']

        title_text = title_text.format(rage, self.baseline_name, self.iStatus, self.iBgColor, self.iColor)
        self.insert_text(self.cm_insertion_title, title_text)

    def add_notes(self) -> None:
        """

        :return: None
        """
        notes_text = r"""
                <div class="content">
                   <div class="container">
                      <h2>NOTES:</h2>
                      <ul style="list-style-type:circle">
                         {0}
                         <li>
                            <b>Please {1} sync to the current baseline</b>
                         </li>
                      </ul>
                   </div>
                </div>"""
        li = ''.join('<li>' + s + "</li>" for s in self.iBuildNotes.split("||"))
        action = "<b>do not</b>" if self.iConfiguration == 'failed' else ''

        notes_text = notes_text.format(li, action)
        self.insert_text(self.cm_insertion_notes, notes_text)

    def add_tasks(self):
        source_task_file = "{0}/{1}/{2}/{2}.html".format(self.docdir, self.release_id, self.baseline_name)
        source_task_file = os.path.realpath(source_task_file)
        if os.path.isfile(source_task_file):
            #Ignore? config_src = codecs.open(aFileName, "r", self.encoding, 'ignore')
            with codecs.open(source_task_file, 'r', 'cp1252') as tasks_text:
                source_task_content = tasks_text.read()
                # \w = Matches Unicode word characters
                # \W = Matches any character which is not a Unicode word character
                # \s = Matches Unicode whitespace characters
                search_pattern = r'<table>[\w|\W|\s]*</table>'
                table_search = re.search(search_pattern, source_task_content)
                table_text = table_search.group(0)                 # Lotus doesn't like styles

            tasks_text = r"""
            <div class="content">
               <div class="container">
                  <h2>ASSOCIATED CHANGES:</h2>
               </div>
            </div>
            <ul style="list-style-type:none">
               <li>
                  <div class="content">
                     <div class="container"> {0} </div>
                  </div>
               </li>
            </ul>
            """
            tasks_text = tasks_text.format(source_task_content)
            self.insert_text(self.cm_insertion_tasks, tasks_text)
        else:
            print("No source file for tasks, missing: {0}".format(source_task_file))

    def add_klocwork_summary(self):
        source_klocwork_file = "{0}/{1}/{baseline}/{baseline}_KLOCWORK.html".format(self.docdir, self.release_id, baseline=self.baseline_name)
        if os.path.exists(source_klocwork_file):
            with open(source_klocwork_file) as tasks_text:
                klocwork_content = tasks_text.read()

            klocwork_text = r"""
            <div class="content">
               <div class="container">
                  <h2>KLOCWORK SUMMARY:</h2>
                     <ul style="list-style-type:none">
                        <li>
                           <div style="width:90%"> {0} </div>
                        </li>
                     </ul>
               </div>
            </div>"""
            klocwork_text = klocwork_text.format(klocwork_content)
            self.insert_text(self.cm_insertion_klocwork, klocwork_text)
        else:
            print("No source file for klocwork, missing: {0}".format(source_klocwork_file))

    def add_build_trend(self):
        # Normalize path to make it compatible with OS
        trend_url = r'{0}/{1}/{2}/buildTimeGraph.png'.format(self.docdir, self.release_id, self.baseline_name)
        trend_url = os.path.normpath(trend_url)

        trend_text = r"""
        <div class="content">
            <div class="container">
               <h2>BUILD TREND:</h2>
                <ul style="list-style-type:none">
                    <li>
                        <div class="responsive-image">
                            <img src="{}" alt="{baseline}" class="responsive-image" />
                        </div>
                    </li>
                </ul>
            </div>
        </div>"""
        trend_text = trend_text.format(trend_url, release=self.release_id, baseline=self.baseline_name)
        self.insert_text(self.cm_insertion_build_trend, trend_text)

    def add_warnings(self):
        warnings_path = "{0}/{1}/{2}/{2}_warnings.log".format(self.docdir, self.release_id, self.baseline_name)

        if os.path.isfile(warnings_path):
            warnings_text = r"""
            <div class="content">
               <div class="container">
               <h2>WARNINGS:</h2>
                    <ul style="list-style-type:none">
                        {0}
                    </ul>
               </div>
            </div><br>"""

            with open(warnings_path) as warnings_doc:
                print("PARSING WARNINGS: {0}".format(warnings_path))
                warnings_lines = warnings_doc.read().splitlines()
            warnings_lines = filter((lambda text: re.match(r"^<li>.*", text)), warnings_lines)

            parsed_warnings = ''.join("{}\r\n".format(warning) for warning in warnings_lines)
            if parsed_warnings:
                warnings_text = warnings_text.format(parsed_warnings)
                self.insert_text(self.cm_insertion_warnings, warnings_text)
        else:
            print("No source file for warnings, missing: {0}".format(warnings_path))

    def add_metrics(self):
        source_metrics_path = "{0}/{release}/{baseline}/{baseline}_METRICS.html".format(self.docdir, release=self.release_id, baseline=self.baseline_name)
        source_metrics_path = os.path.normpath(source_metrics_path)

        print('Checking for: ', source_metrics_path)
        if os.path.isfile(source_metrics_path):
            with open(source_metrics_path) as tasks_text:
                source_metrics_content = tasks_text.read()

            metrics_text = r"""
            <div class="content">
               <div class="container">
                  <h2>BUILD METRICS:</h2>
                  <ul style="list-style-type:none">
                     <li>
                        <div> {0} </div>
                     </li>
                  </ul>
               </div>
            </div>
            """
            metrics_text = metrics_text.format(source_metrics_content)
            self.insert_text(self.cm_insertion_metrics, metrics_text)
        else:
            print("No source file for metrics, missing: {0}".format(source_metrics_path))

    def save_template(self, aDocumentDir) -> str:
        """

            :rtype : str
            """
        # Sanitize the inputs
        docdir = aDocumentDir.strip()
        release = self.release_id
        baseline = self.baseline_name

        # if it's a new baseline, prepare the directory
        release_dir = os.path.join(docdir, release)
        createdir(release_dir)

        baseline_dir = os.path.join(release_dir, baseline)
        createdir(baseline_dir)

        # Create the full path and save it
        aFileName = os.path.join(baseline_dir, r"{0}_MAIL.html".format(baseline))
        return BuildDocument.save_template(self, aFileName)
# End EmailDocument
