#!/usr/bin/python
# ******************************************************************************
# *
# * (c) 2013-2017 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:  confluence_promote_report.py
# *
# * Description:
# *
# ******************************************************************************
import glob
import os
import re
import shutil
import sys

from datetime import datetime

import numpy

from cmlib.confluence.util import write_confluence, download_manifests
from cmlib.util import util, git
from cmlib.util.util import header, load_properties, publish_url

# Prepare environment
try:
    BUIDIR = os.environ['BUIDIR']
    SCRDIR = os.environ['SCRDIR']
    DOCDIR = os.environ['DOCDIR']
except KeyError:
    raise BaseException("Environment not set")


def main():
    """

    :return:
    """

    # Command-Line arguments
    release_id = sys.argv[1]
    # Main execution
    # Get the git tags
    util.header('Download {} manifests'.format(release_id))
    otp_repo, *ignore = download_manifests()

    promote_name = '{}-promote'.format(release_id)
    promote_directory = os.path.join(DOCDIR, promote_name)
    lookout_directory = os.path.realpath(os.path.join(promote_directory, r"*.txt"))
    promote_files = glob.glob(lookout_directory)

    header("Calculate KPI")
    data = dict()

    columns = ["S-SHOWSTOPPER", "A-SEVERE", "CORE DUMPS"]
    for promote_file in promote_files:
        filename, extension = os.path.splitext(os.path.basename(promote_file))
        print('Checking for {}'.format(filename))
        # Populate columns & data
        kpi = load_properties(promote_file)
        row_values = {}
        for key, value in kpi.items():
            if key not in columns:
                continue
            row_values.update({key: int(value)})

        jenkins_build = re.match(r'({}_JENKINS_\d+)'.format(release_id), filename).group()

        # At this moment the git tags seem the best options to retrieve the timestamp as
        # * Jenkins builds are rotated
        # * change-logs are rotated less frequently but still erased
        # * the file itself does not have a timestamp value nor the cvalue can be trust.
        build_date = git.get_commit_date(otp_repo.git_dir, jenkins_build)
        if build_date:
            data.update({build_date[-1]: row_values})
        else:
            print("No metadata available for {}".format(jenkins_build))

    # Create report object which creates output
    try:
        png_output_files = [ '{}_kpi.png'.format(column.replace(' ','')) for column in columns]
        today = datetime.now().strftime("%Y-%m-%d-%H-%M-%S")

        util.header("Generate DataFrame")
        import pandas as pd
        from pandas.plotting import register_matplotlib_converters
        register_matplotlib_converters()

        df = pd.DataFrame.from_dict(data, orient='index', columns=columns).sort_index()
        print(df)

        util.header("Generate Graphs")
        import matplotlib.pyplot as plt

        names = df.index.tolist()
        for index, column in enumerate(columns):
            fig, axs = plt.subplots(figsize=(15, 5), sharey=True)
            values = list(df[column])
            # Fixing output to bar
            method = 'plot' if column == 'A-SEVERE' else 'bar'
            getattr(axs, method)(names, values)

            x = list(range(len(names)))
            trend_values = numpy.polyfit(x, values, deg=3)
            trend_function = numpy.poly1d(trend_values)
            axs.plot(names, trend_function(x), "r--")

            fig.suptitle(column)
            plt.savefig(png_output_files[index])

            # Upload the resource
            kpi_path = os.path.join(promote_directory, png_output_files[index])
            kpi_archive_path = os.path.join(promote_directory, 'kpi_{}_{}.png'.format(column.replace(' ',''), today))
            print("Copying from: {} -> {}".format(png_output_files[index], kpi_path))
            shutil.copy(png_output_files[index], kpi_path)
            print("Copying from: {} -> {}".format(png_output_files[index], kpi_archive_path))
            shutil.copy(png_output_files[index], kpi_archive_path)

    except ImportError as e:
        util.debug("Error {}".format(e.msg))
        util.warning('Unable to generate graphs')

    # Print all the information
    util.header2('Generate HTML report')
    html_template = """<p>
  <a href="{publish_url}/documents/{release_id}/{plot_name}">
    <ac:image>
      <ri:url ri:value="{publish_url}/documents/{release_id}/{plot_name}"/>
    </ac:image>
  </a>
</p>
"""
    html_content = '\n'.join(html_template.format(release_id=promote_name,
                                                  publish_url=publish_url,
                                                  plot_name=png_output_files[index]) for index, column in  enumerate(columns))

    #
    # Confluence connection
    #
    util.header2('Writing to confluence')
    parent_page = 'Auto-Generated'
    confluence_page_title = 'Promote Metrics'
    write_confluence(confluence_page_title, html_content, parent_page)


if __name__ == '__main__':
    main()
