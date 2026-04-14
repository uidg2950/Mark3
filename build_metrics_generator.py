#!/usr/bin/python
# ******************************************************************************
# *
# *  (c) 2016-2020 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename:     build_metrics_generator.py
# *
# *  Description:
# *     Generates an HTML page with established Build metrics
# *         - Instance for metrics
# *         - Build graph
# *
# ******************************************************************************
import os
import re
import sys
import codecs
from urllib import error

from cmlib.documents.metrics.metrics_ctp import CTPMetricsDocument
from cmlib.documents.metrics.metrics_etp import ETPMetricsDocument
from cmlib.documents.metrics.metrics_otp import OTPMetricsDocument
from cmlib.jenkins.query import JenkinsAPI
from cmlib.util import util
from cmlib.util.sanitize import sanitizeString

# Prepare environment
from cmlib.util.release import edison_releases, bell_releases, watson_releases, \
    fermi_releases

try:
    buidir = os.environ['BUIDIR']
    scrdir = os.environ['SCRDIR']
    docdir = os.environ['DOCDIR']
except KeyError:
    raise BaseException("ERROR: environment not set")


def is_otp_platform(release_id):
    """

    :param release_id: string
    :return:
    """
    return bell_releases.match(release_id) or watson_releases.match(release_id) or \
           edison_releases.match(release_id) or fermi_releases.match(release_id)


# Command line arguments
release_id = sys.argv[1]
baseline_name = sys.argv[2]
build_url = sys.argv[3]
previous_baseline = sys.argv[4] if len(sys.argv) > 4 else ""

# Sanitize
release_id = sanitizeString(release_id).split('/')[0]
baseline_name = sanitizeString(baseline_name)

# Template file used for results
template_doc = util.find_path(util.cmlib_dir, 'pipeline_template.html')

# parsing command line arguments
build_url += '/' if build_url[-1] != '/' else ''
build_log_url = "{}consoleText".format(build_url)

# Document object to store data
util.header("Parsing Metrics")

if is_otp_platform(release_id):
    metrics = OTPMetricsDocument(template_doc, release_id, baseline_name, build_log_url)
elif 'Tvip' in release_id:
    metrics = ETPMetricsDocument(template_doc, release_id, baseline_name, build_log_url, previous_baseline)
else:
    metrics = CTPMetricsDocument(template_doc, release_id, baseline_name, build_log_url)

util.header('Saving Document')
metrics.save_template(docdir)
# End: Parsing Metrics

util.header2('Get buildTimeGraph')
try:
    with JenkinsAPI(initialize=False) as jenkins_query:
        build_graph_url = '/'.join(build_url.split('/')[:-2]) + '/buildTimeGraph/png'
        build_graph_url = re.sub(r'^http://', r'https://', build_graph_url)
        save_graph_to = os.path.join(docdir, release_id, baseline_name, 'buildTimeGraph.png')

        # Output goes nowhere, we only need the opener object to reuse the cookies.
        file_content = jenkins_query.get_file(build_graph_url)

        print('Saving build graph to: {}'.format(save_graph_to))
        with codecs.open(save_graph_to, "wb") as file:
            file.write(file_content)
except error.HTTPError:
    print("Unable to fetch {}".format(save_graph_to))
