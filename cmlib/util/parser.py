#!/usr/bin/python
"""
# ****************************************************************************
# *
# * (c) 2020-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     warnings/util.py
# *
# * Description:  Utilities meant for warnings_finder.py
# *
# *
# *****************************************************************************
"""
import codecs
import os
import re

from cmlib.util import encoding, util
from cmlib.util.util import end_line

WARNINGS_PATTERN = re.compile(r"""(
                                (?<![0])\swarning
                                | warning:
    )""", re.VERBOSE + re.IGNORECASE)


ERRORS_PATTERN = re.compile(r'''(
                                 command\snot\sfound
                                | artifact\slisted\son.+artifacts-denylist
                                | binary\soperator\sexpected
                                | can't\sopen\s.+:\sno\ssuch\sfile\sor\sdirectory
                                | conflicts\swith\sfile\sfrom\spackage
                                | connection\sto\s[^\s]+\srefused
                                | could\snot\sfind                 # TVIP errors
                                | could\snot\sread\ssymbols
                                | cp:\scannot\sstat
                                | error!!
                                | error(\s)?[1-9][0-9]*
                                | error(s)?:
                                | error\s\(\w+:\d+\)
                                | errorlevel\sis\s:\s[1-9][0-9]*   # TVIP errors
                                | exception:
                                | fatal:
                                | file\sin\swrong\sformat
                                | file\slisted\stwice
                                | install:\scannot\s(create|change|stat)
                                | installing\spackage\s.+\sneeds
                                | is\snot\sa\svalid\slibtool\sobject
                                | kwpython:\sInput/output\serror
                                | ld:\scannot\sfind\s-l
                                | license\slocation\snot\smounted
                                | no\spackage\s'[a-z\-]+'\sfound
                                | no\srule\sto\smake\starget
                                | package\s[a-z\-]+\swas not found
                                | parameter\snull\sor\snot\sset
                                | permission\sdenied
                                | ret_code=[1-9][0-9]*
                                | returned\s[1-9][0-9]*
                                | segmentation\sfault
                                | try\sby\sadapting\sthe\sproject\sconfiguration    # Deny list
                                | :\sundefined\ssymbol:
                                | unknown command
                                 )''', re.VERBOSE + re.IGNORECASE)

# Since look-behind requires fixed-width pattern we chose to use a second revision layer
EXCLUDED_ERRORS_PATTERN = re.compile(r'''(
    ignored
    | DPRINTF\(FTM_DBG_ERROR                                     #
    | ds_log_med                                                 #
    | checking\swhether\sto\sdisable                             # sudo-all
    | verbose\serrors:\s+enabled                                 # curl-all
    | error:\s%s:%u                                              # qcom-bsp--apps-fs-scrub-daemon
    | error:\s0x%x"                                              # qcom-bsp--apps-mcm-core
    | DC_Trace_Print(_Info)?                                     # conti-tvip-microsar
    | LOG_MSG_(INFO|INFO01|ERROR)                                # qcom
    | tpLOG_(info|error|osErr|debug)                             # Google Test
    | \d+/\d+\s(Test|MemCheck)\s+\#\d+:                          # Google Test
    | printf\("ERROR:                                            # caf-data-ipa-cfg-mgr
    | snprintf\(buffer_send                                      # caf-data-ipa-cfg-mgr
    | error:\sfoff=%lu                                           # lmbench
    | DEBUG:\s{2}                                                # integrated_into
)''', re.VERBOSE + re.IGNORECASE)


def attach_errors(files_in_scope, warnings_only=False):
    """ Based on a list of files return a pair or lists containing its warnings and errors """
    errors = []
    warnings = []

    for file_to_inspect in files_in_scope:
        if os.path.exists(file_to_inspect):
            with codecs.open(file_to_inspect, "r", encoding, 'ignore') as file_h:
                file_txt = file_h.read()

            for line in file_txt.splitlines():
                line = line.strip()
                if WARNINGS_PATTERN.search(line):
                    warnings.append("[{0:<{len}}]  {1}".format(file_to_inspect, line, len=100))

                if not warnings_only and ERRORS_PATTERN.search(line):
                    # Second round filtering
                    if not EXCLUDED_ERRORS_PATTERN.search(line):
                        errors.append("[{0:<{len}}]:  {1}".format(file_to_inspect, line, len=100))
        else:
            print("ERROR: {} cannot be found".format(file_to_inspect))

    return warnings, errors


def search_files(log_file_path):
    """ Based on a collection of directories search for all files """
    log_file_list = []
    for file_path in log_file_path:

        # This is to catch cases on which the split command returns empty elements
        if not file_path:
            continue

        # Avoid problems with ported paths from other OSs
        file_path = os.path.normpath(file_path)

        for paths, _, files in os.walk(file_path):
            log_file_list.extend([os.path.join(paths, f) for f in files])

    return log_file_list


def generate_bew_files(warnings, errors, base_name, output_path):
    """
    Based on a list of warnings and errors, generate output files
    """

    util.header2("Saving documents")
    warnings_path_output = os.path.join(output_path, "{}_warnings.txt".format(base_name))
    with codecs.open(warnings_path_output, "w", encoding, 'ignore') as warnings_file:
        warnings_file.writelines(line + end_line for line in sorted(warnings))
        print('Warning count up to {}'.format(len(warnings)))
    print("Saving warning document as: {0}".format(warnings_path_output))

    errors_path_output = os.path.join(output_path, "{}_errors.txt".format(base_name))
    with codecs.open(errors_path_output, "w", encoding, 'ignore') as errors_file:
        errors_file.writelines(line + end_line for line in sorted(errors))
        print('Error count up to {}'.format(len(errors)))
    print("Saving error document as: {0}".format(errors_path_output))
