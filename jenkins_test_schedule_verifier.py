#!/usr/bin/python
# *****************************************************************************
# *
# * (c) 2018 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename: jenkins_test_schedule_verifier.py
# *
# * Description: Writes to a .properties file the tuple <DOMAIN>=<DOMAIN> if
#*               test schedule allows the execution.
# *****************************************************************************
import sys
from cmlib.util import util

# command line arguments
mode = sys.argv[1] # After or before reference local time given, i.e "after"
time_ref = sys.argv[2] # Reference local time i.e 14 hrs
domain = sys.argv[3] # Test domain to add

properties_text = util.test_schedule(mode, time_ref, domain)
properties_text = ''.join(properties_text)

# Promote env variables
job_name = util.get_job_name()
properties_text = '{}={}\n'.format(domain, properties_text)
properties_filename = '{}.properties'.format(job_name)
util.text_to_file(properties_filename, properties_text)

util.header("END OF EXECUTION")
