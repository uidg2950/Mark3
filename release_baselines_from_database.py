#!/usr/bin/python
"""
# *****************************************************************************
# *
# *  (c) 2025 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:  release_baselines_from_database.py
# *
# *   Description:  Extracts the otp, tvip, line, requirements and architecture
# *                 labels from release plan in the database. So ALL otp/tvip releases needed for
# *                 a certain Line release need to be included in the line_versions file.
# ******************************************************************************
"""

import sys

import urllib.request
import json
import contextlib
import re

from cmlib.util.util import DB_URL, platform, header, debug

# command line arguments
RELEASE_ID = sys.argv[1]
BASELINE = sys.argv[2]

# Initialize dictionaries to store key-value pairs
OTP_BASELINE = []
OTP_BASELINE_EB = []
TVIP_XL_BASELINE = []
TVIP_EB_BASELINE = []
IMX_BASELINE = []
IMX_BASELINE_EB = []

# pre-initialization of the local variables
baseline_url = DB_URL + "baseline=" + BASELINE
pattern_4g = re.compile("sa415m")
pattern_sop = re.compile("sop")
pattern_a35_vector = re.compile("imx8")
pattern_a35_eb = re.compile("imx8-eb")
VECTOR = False
EB = False
STATUS_VECTOR_HOLD = ""
STATUS_EB_HOLD = ""
STATUS_A7_HOLD = ""
status_eb = ""
status_vector = ""
status_a7 = ""
PLATFORM_NAME_EB = ""
PLATFORM_LABEL_ = ""
A7_INDEX = 0

if bool(pattern_4g.search(RELEASE_ID)):
    TVIP_RELEASE_ID = "tvip_tresos"
else:
    TVIP_RELEASE_ID = "tvip_tresos_le_2_1"

if bool(pattern_sop.search(RELEASE_ID)):
    THRESHOLD = 0 # sop lines could have a baseline number ends on 0
else:
    THRESHOLD = 1 # generic lines don't end with 0

# this is to get the baseline database content
header("Checking if {baseline} is in the Release Plan Data Base".format(baseline=BASELINE))
with contextlib.closing(urllib.request.urlopen(baseline_url)) as url:
    data = json.loads(url.read().decode('utf-8'))
    if any("line" in s for s in data):
        # take a 0 data entry since on the baseline, we don't have other entries,
        # thus we shouldn't search for it
        platform_label = data[0].get('platform_label')
        PLATFORM_LABEL_URL = DB_URL + "platform_label=" + platform_label
        debug("Baseline {baseline} found!\n".format(baseline=BASELINE))
    else:
        debug("Baseline {baseline} not found in the Release Plan!".format(baseline=BASELINE))
        exit(1)
# this is to get the platform label database content, based on the appropriate baseline entry
debug("Opening: {url}".format(url=PLATFORM_LABEL_URL))
with contextlib.closing(urllib.request.urlopen(PLATFORM_LABEL_URL)) as url:
    data = json.loads(url.read().decode('utf-8'))
    if any("line" in s for s in data):
        debug("Platform Label:\t {platform_label}".format(platform_label=platform_label))
        PLATFORM_LABEL_ = platform_label
        for i in range(len(data)):
            line = data[i].get('line')
            if bool(pattern_a35_vector.search(line)) and not bool(pattern_a35_eb.search(line)):
                VECTOR_INDEX = i
                VECTOR = True
            if bool(pattern_a35_eb.search(line)):
                EB_INDEX = i
                EB = True
                PLATFORM_NAME_EB = platform[TVIP_RELEASE_ID]
        # if the baseline doesn't contain the EB entry, but it has the Vector one,
        # then we should take only the Vector entries,
        # if the Vector doesn't exist, then we should take only the EB entries
        if VECTOR:
            tvip_xl_baseline = data[VECTOR_INDEX].get('tvip_labels')
            tvip_xl_baseline = tvip_xl_baseline[0].split(',')[0].strip('["]')
            status_vector = data[VECTOR_INDEX].get('status')
            current_year = data[VECTOR_INDEX].get('build_date').split('-')[0]
            requirements_baseline = data[VECTOR_INDEX].get('requirements_baseline')
            architecture_baseline = data[VECTOR_INDEX].get('architecture_baseline')
            imx_releases_label = data[VECTOR_INDEX].get('imx_releases_label')
            imx_releases_label = imx_releases_label[0].split(',')[0].strip("[']")
            # Append the extracted values to the respective variables
            TVIP_XL_BASELINE.append(tvip_xl_baseline)
            OTP_BASELINE.append(BASELINE)
            IMX_BASELINE.append(imx_releases_label)
            debug("VECTOR Baseline: {tvip_vector}".format(tvip_vector=tvip_xl_baseline))
        if EB:
            current_year = data[EB_INDEX].get('build_date').split('-')[0]
            requirements_baseline = data[EB_INDEX].get('requirements_baseline')
            architecture_baseline = data[EB_INDEX].get('architecture_baseline')
            status_eb = data[EB_INDEX].get('status')
            tvip_eb_baseline = data[EB_INDEX].get('tvip_labels')
            tvip_eb_baseline = tvip_eb_baseline[0].split(',')[0].strip('["]')
            # Append the extracted values to the respective variables
            TVIP_EB_BASELINE.append(tvip_eb_baseline)
            OTP_BASELINE_EB.append(BASELINE)
            IMX_BASELINE_EB.append(imx_releases_label)
            debug("EB Baseline:\t {tvip_eb}".format(tvip_eb=tvip_eb_baseline))
        # in case if we don't have the A35 versions,
        # then we should take the values from the A7 instance,
        # all values will be taken from it
        if not VECTOR and not EB:
            requirements_baseline = data[A7_INDEX].get('requirements_baseline')
            tvip_xl_baseline = data[A7_INDEX].get('tvip_labels')
            tvip_xl_baseline = tvip_xl_baseline[0].split(',')[0].strip('["]')
            status_a7 = data[A7_INDEX].get('status')
            current_year = data[A7_INDEX].get('build_date').split('-')[0]
            architecture_baseline = data[A7_INDEX].get('architecture_baseline')
            imx_releases_label = data[A7_INDEX].get('imx_releases_label')
            imx_releases_label = imx_releases_label[0].split(',')[0].strip("[']")
            # Append the extracted values to the respective variables
            TVIP_XL_BASELINE.append(tvip_xl_baseline)
            OTP_BASELINE.append(BASELINE)
            IMX_BASELINE.append(imx_releases_label)
            debug("VECTOR Baseline: {tvip_vector}".format(tvip_vector=tvip_xl_baseline))
        debug("IMX8 Baseline:\t {imx_baseline}".format(imx_baseline=imx_releases_label))
        debug("Requirements Baseline: {req_baseline}".format(req_baseline=requirements_baseline))
        debug("Architecture Baseline: {arch_baseline}".format(arch_baseline=architecture_baseline))
    else:
        debug("Baseline {baseline} not found in the Release Plan!".format(baseline=BASELINE))
        exit(1)

# usually we have to list about 100 baselines,
# so taking the number in 2 times bigger will be safe
# and we can consider it as a stop signal for the infinite loop
NUMBER_OF_RETRIES = 200

header("Looking for baselines included in this release")
while NUMBER_OF_RETRIES > 0:
    version = BASELINE.split('-')[-1].split(".")
    BASELINE_VERSION_MINOR = version[-1]
    BASELINE_VERSION_MAJOR = version[-2]
    if int(BASELINE_VERSION_MINOR) == THRESHOLD:
        # we will stop searching for either Vector  or EB release if
        # they both will be sitting on the Delivered (DLV) or Engineering (ENG) labels
        if status_vector in {"DLV", "ENG"}:
            if status_eb in {"DLV", "ENG"}:
                break
        if status_a7 in {"DLV", "ENG"}:
            break
        if int(BASELINE_VERSION_MAJOR) == int("0"):
            break
        # start searching for the previous remote baseline,
        # with previous major version, the minor version will start from 99
        BASELINE_VERSION_MAJOR = str(int(BASELINE_VERSION_MAJOR) - 1)
        BASELINE_VERSION_MINOR = "99"
        for index in range(int(BASELINE_VERSION_MINOR) + 1):
            BASELINE_TEMP = ""
            version = BASELINE.split('-')[-1].split(".")
            baseline_version = BASELINE_VERSION_MAJOR + '.' + BASELINE_VERSION_MINOR
            version = ".".join(version[:-2]) + '.' + baseline_version
            for x in BASELINE.split('-')[:-1]:
                BASELINE_TEMP = BASELINE_TEMP + x + "-"
            BASELINE = str(BASELINE_TEMP)  + str(version)
            baseline_url = DB_URL + "baseline=" + BASELINE
            with contextlib.closing(urllib.request.urlopen(baseline_url)) as url:
                data = json.loads(url.read().decode('utf-8'))
            if any("line" in s for s in data):
                break
            if int(BASELINE_VERSION_MINOR) > THRESHOLD:
                BASELINE_VERSION_MINOR = str(int(BASELINE_VERSION_MINOR) - 1)
    else:
        if int(BASELINE_VERSION_MINOR) > THRESHOLD:
            BASELINE_VERSION_MINOR = str(int(BASELINE_VERSION_MINOR) - 1)

    if int(BASELINE_VERSION_MAJOR) == int("0") and int(BASELINE_VERSION_MINOR) == THRESHOLD:
        break
    # calculate the baseline , at the end should be like, e.g.: otp-sa415m-3.1.19.25
    version = BASELINE.split('-')[-1].split(".")
    baseline_version = BASELINE_VERSION_MAJOR + '.' + BASELINE_VERSION_MINOR
    BASELINE_TEMP = ""
    version = ".".join(version[:-2]) + '.' + baseline_version
    for x in BASELINE.split('-')[:-1]:
        BASELINE_TEMP = BASELINE_TEMP + x + "-"
    BASELINE = str(BASELINE_TEMP)  + version
    baseline_url = DB_URL + "baseline=" + BASELINE
    with contextlib.closing(urllib.request.urlopen(baseline_url)) as url:
        data = json.loads(url.read().decode('utf-8'))
    if any("line" in s for s in data):
        # take a 0 data entry since on the baseline, we don't have other entries,
        # thus we shouldn't search for it
        platform_label = data[0].get('platform_label')
        PLATFORM_LABEL_URL = DB_URL + "platform_label=" + platform_label
        debug("Looking for: {baseline}...".format(baseline=BASELINE))
        with contextlib.closing(urllib.request.urlopen(PLATFORM_LABEL_URL)) as platform_url:
            data = json.loads(platform_url.read().decode('utf-8'))
            if any("line" in s for s in data):
                EB = False
                VECTOR = False
                for i in range(len(data)):
                    line = data[i].get('line')
                    if bool(pattern_a35_vector.search(line)) and not bool(pattern_a35_eb.search(line)):
                        VECTOR_INDEX = i
                        VECTOR = True
                    if bool(pattern_a35_eb.search(line)):
                        EB_INDEX = i
                        EB = True
                        PLATFORM_NAME_EB = platform[TVIP_RELEASE_ID]
                # if the baseline doesn't contain the EB entry, but it has the Vector one,
                # then we should take only the Vector entries,
                # if the Vector doesn't exist, then we should take only the EB entries
                if VECTOR:
                    tvip_xl_baseline = data[VECTOR_INDEX].get('tvip_labels')
                    tvip_xl_baseline = tvip_xl_baseline[0].split(',')[0].strip('["]')
                    build_date_year = data[VECTOR_INDEX].get('build_date').split('-')[0]
                    imx_releases_label = data[VECTOR_INDEX].get('imx_releases_label')
                    imx_releases_label = imx_releases_label[0].split(',')[0].strip("[']")
                    if STATUS_VECTOR_HOLD == "":
                        status_vector = data[VECTOR_INDEX].get('status')
                if EB:
                    build_date_year = data[EB_INDEX].get('build_date').split('-')[0]
                    tvip_eb_baseline = data[EB_INDEX].get('tvip_labels')
                    tvip_eb_baseline = tvip_eb_baseline[0].split(',')[0].strip('["]')
                    if STATUS_EB_HOLD == "":
                        status_eb = data[EB_INDEX].get('status')
                # in case if we don't have the A35 versions,
                # then we should take the values from the A7 instance,
                # all values will be taken from it
                if not VECTOR and not EB:
                    tvip_xl_baseline = data[A7_INDEX].get('tvip_labels')
                    tvip_xl_baseline = tvip_xl_baseline[0].split(',')[0].strip('["]')
                    build_date_year = data[A7_INDEX].get('build_date').split('-')[0]
                    imx_releases_label = data[A7_INDEX].get('imx_releases_label')
                    imx_releases_label = imx_releases_label[0].split(',')[0].strip("[']")
                    if STATUS_A7_HOLD == "":
                        status_a7 = data[A7_INDEX].get('status')
                # we will stop searching for either Vector  or EB release if
                # they both will be sitting on the Delivered (DLV) or Engineering (ENG) labels
                if status_vector in {"DLV", "ENG"}:
                    if status_eb in {"DLV", "ENG"}:
                        debug("\tNot included in this Vector Release")
                        debug("\tNot included in this EB Release")
                        break
                # if the Vector status is Delivered (DLV) or Engineering (ENG)
                # then we don't need to continue search for it, but to continue search for EB
                if status_vector in {"DLV", "ENG"}:
                    STATUS_VECTOR_HOLD = status_vector
                    debug("\tNot included in this Vector Release")
                    if EB:
                        debug("EB versions:")
                        debug("\tIMX8: {imx8}".format(imx8=imx_releases_label))
                        IMX_BASELINE_EB.append(imx_releases_label)
                        debug("\tOTP: {otp}".format(otp=BASELINE))
                        OTP_BASELINE_EB.append(BASELINE)
                        debug("\tTVIP: {tvip}".format(tvip=tvip_eb_baseline))
                        TVIP_EB_BASELINE.append(tvip_eb_baseline)
                    else:
                        break
                # if the EB status is Delivered (DLV) or Engineering (ENG)
                # then we don't need to continue search for it, but to continue search for Vector
                elif status_eb in {"DLV", "ENG"}:
                    STATUS_EB_HOLD = status_eb
                    debug("\tNot included in this EB Release")
                    if VECTOR:
                        debug("Vector versions")
                        debug("\tIMX8: {imx8}".format(imx8=imx_releases_label))
                        IMX_BASELINE.append(imx_releases_label)
                        debug("\tOTP: {otp}".format(otp=BASELINE))
                        OTP_BASELINE.append(BASELINE)
                        debug("\tTVIP: {tvip}".format(tvip=tvip_xl_baseline))
                        TVIP_XL_BASELINE.append(tvip_xl_baseline)
                    else:
                        break
                # in case if we don't have the A35 versions,
                # then we should take the values from the A7 instance,
                # all values will be taken from it
                elif status_a7 in {"DLV", "ENG"}:
                    debug("{a7_index} status: {status}".format(a7_index=A7_INDEX, status=status_a7))
                    debug("\tIMX8: {imx8}".format(imx8=imx_releases_label))
                    IMX_BASELINE.append(imx_releases_label)
                    debug("\tOTP: {otp}".format(otp=BASELINE))
                    OTP_BASELINE.append(BASELINE)
                    debug("\tTVIP: {tvip}".format(tvip=tvip_xl_baseline))
                    TVIP_XL_BASELINE.append(tvip_xl_baseline)
                    STATUS_A7_HOLD = status_a7
                    break
                # if none of EB or Vector are Delivered (DLV) or Engineering (ENG)
                # then we should continue search for both  of them
                else:
                    if VECTOR:
                        debug("Vector versions")
                        debug("\tIMX8: {imx8}".format(imx8=imx_releases_label))
                        IMX_BASELINE.append(imx_releases_label)
                        debug("\tOTP: {otp}".format(otp=BASELINE))
                        OTP_BASELINE.append(BASELINE)
                        debug("\tTVIP: {tvip}".format(tvip=tvip_xl_baseline))
                        TVIP_XL_BASELINE.append(tvip_xl_baseline)
                    if EB:
                        debug("EB versions:")
                        debug("\tIMX8: {imx8}".format(imx8=imx_releases_label))
                        IMX_BASELINE_EB.append(imx_releases_label)
                        debug("\tOTP: {otp}".format(otp=BASELINE))
                        OTP_BASELINE_EB.append(BASELINE)
                        debug("\tTVIP: {tvip}".format(tvip=tvip_eb_baseline))
                        TVIP_EB_BASELINE.append(tvip_eb_baseline)
                    # in case if we don't have the A35 versions,
                    # then we should take the values from the A7 instance,
                    # all values will be taken from it
                    if not VECTOR and not EB:
                        debug("\tIMX8: {imx8}".format(imx8=imx_releases_label))
                        IMX_BASELINE.append(imx_releases_label)
                        debug("\tOTP: {otp}".format(otp=BASELINE))
                        OTP_BASELINE.append(BASELINE)
                        debug("\tTVIP: {tvip}".format(tvip=tvip_xl_baseline))
                        TVIP_XL_BASELINE.append(tvip_xl_baseline)
            else:
                debug("Baseline {baseline} not found in the Release Plan!".format(baseline=BASELINE))
                exit(1)
    else:
        # assuming that there is A7 entry only available
        # we will exit in case there is no DLV or ENG status for A7
        # will be applicable only for SOP line, otherwise we process this as an error
        if not VECTOR and not EB:
            if bool(pattern_sop.search(RELEASE_ID)):
                break
        debug("Baseline {baseline} not found in the Release Plan!".format(baseline=BASELINE))
        exit(1)
    NUMBER_OF_RETRIES -= 1

# reverse the ordering in the baseline and TVIP arrays,
# so they will be stored to the file from the minor to the major version
OTP_BASELINE = OTP_BASELINE[::-1]
IMX_BASELINE = IMX_BASELINE[::-1]
TVIP_XL_BASELINE = TVIP_XL_BASELINE[::-1]
OTP_BASELINE_EB = OTP_BASELINE_EB[::-1]
IMX_BASELINE_EB = IMX_BASELINE_EB[::-1]
TVIP_EB_BASELINE = TVIP_EB_BASELINE[::-1]

# Remove any duplicate baseline it might have
OTP_BASELINE = list(dict.fromkeys(OTP_BASELINE))
IMX_BASELINE = list(dict.fromkeys(IMX_BASELINE))
TVIP_XL_BASELINE = list(dict.fromkeys(TVIP_XL_BASELINE))
OTP_BASELINE_EB = list(dict.fromkeys(OTP_BASELINE_EB))
IMX_BASELINE_EB = list(dict.fromkeys(IMX_BASELINE_EB))
TVIP_EB_BASELINE = list(dict.fromkeys(TVIP_EB_BASELINE))

# Write the content to a file line_versions.txt
header("Creating line versions files")
try:
    debug("Writing file: 'line_versions.txt'")
    with open('line_versions.txt', 'w') as file:
        file.write(str("PLATFORM_NAME=" + platform[RELEASE_ID]+ '\n'))
        file.write(str("OTP_BASELINE=" + ','.join(OTP_BASELINE) + '\n'))
        file.write(str("REL_NAME=" + PLATFORM_LABEL_ + '\n'))
        file.write(str("REQ_BASELINE=" + requirements_baseline +'\n'))
        file.write(str("OTP_ARCH_BASELINE=" + architecture_baseline + '\n'))
        file.write(str("IMX_BASELINE=" + ','.join(IMX_BASELINE) + '\n'))
        file.write(str("TVIP_XL_BASELINE=" + ','.join(TVIP_XL_BASELINE) + '\n'))
    debug("'line_versions.txt' saved!")
except:
    debug("Couldn't save 'line_versions.txt'")

# Write the content to a file line_versions_eb.txt
try:
    debug("Writing file: 'line_versions_eb.txt'")
    with open('line_versions_eb.txt', 'w') as file:
        file.write(str("PLATFORM_NAME=" + PLATFORM_NAME_EB + '\n'))
        file.write(str("OTP_BASELINE=" + ','.join(OTP_BASELINE_EB) + '\n'))
        file.write(str("REL_NAME=" + PLATFORM_LABEL_ + '\n'))
        file.write(str("REQ_BASELINE=" + requirements_baseline + '\n'))
        file.write(str("OTP_ARCH_BASELINE=" + architecture_baseline + '\n'))
        file.write(str("IMX_BASELINE=" + ','.join(IMX_BASELINE_EB) + '\n'))
        file.write(str("TVIP_EB_BASELINE=" + ','.join(TVIP_EB_BASELINE) + '\n'))
    debug("'line_versions_eb.txt' saved!")
except:
    debug("Couldn't save 'line_versions_eb.txt'")
