#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2016-2025 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     bulk_baselineplan.py
# *
# * Description: bulk a bunch of baseline plan to the database.
# *
# * Requirements: Python 3.5
# * Instructions
# *
# * 1. generate locally the CSV/ folder with the baseline planning based on
# *     release plan excel named as <FERMI_LABEL>.csv, e.g. CSV/FERMI_AP_4_5G.cvs
# * 2. acceptance test for the CSV file, execute
# *     $ python bulk_baselineplan.py <FERMI_LABEL>. see options in FERMI_DIC variable
# * 3. validate if not exist some error and the JSON object output is correct
# * 4. run script to bulk the data and wait to finish.
# *     $ python bulk_baselineplan.py FERMI_LABEL post
# * 5. if you want, you'll see the new planning on Release Plan web application.
# *     Go to http://qh00380vmx.qh.us.int.automotive-wan.com:8000/telematics/baselineplan/
# *     API REST:
# *     http://qh00380vmx.qh.us.int.automotive-wan.com:8000/api/baselineplan/?build_date=2021-02-25
# *
# *
# *
# *****************************************************************************
"""
import sys
import csv
import datetime
import json
import requests

from cmlib.util.util import URI, SERVER_TO_DB, FERMI_DICT

# columns constants CSV definition
WEEK_COLUMN = 0
PLATFORM_LABEL_COLUMN = 1
SPRINT_COLUMN = 8
BUILD_DATE_COLUMN = 2
BASELINE_VERSION = 9
MODEM_LABEL_COLUMN = 10
IMX8_BASELINE_VERSION = 12
TVIP_EB_LABEL = 11
TVIP_VECTOR_LABEL = 13
REQUIREMENTS_COLUMN = 15
ARCHITECTURE_COLUMN = 16
FOLDER_NOTES_COLUMN_4_5G = 20
FOLDER_NOTES_COLUMN_5G = 19

# Flag to enable send the request
POST = False

if len(sys.argv) < 2 or len(sys.argv) > 3:
    raise BaseException("FERMI.py FERMI_LABEL <post>")

FERMI_LABEL = sys.argv[1]
if FERMI_LABEL not in FERMI_DICT.keys():
    raise BaseException("FERMI_LABELS: {}".format(FERMI_DICT.keys()))

if len(sys.argv) == 3 and str(sys.argv[2]).lower() == "post":
    POST = True

#**********************************************
BASELINE_FILES = "CSV/{}.csv".format(FERMI_LABEL)
with open(BASELINE_FILES) as csv_file:
    # read contect from csv_file in the current path CSV/
    csv_reader = csv.reader(csv_file, delimiter=',')
    LINE_COUNT = 0

    #Determining TVIP collumn
    if "_EB_" in FERMI_LABEL:
        TVIP_LABEL = TVIP_EB_LABEL
    elif "CONMOD" in FERMI_LABEL:
        TVIP_LABEL = ""
    else:
        TVIP_LABEL = TVIP_VECTOR_LABEL

    #Determining Folder collumn
    if "AP_4_5G" in FERMI_LABEL:
        FOLDER_NOTES_COLUMN = FOLDER_NOTES_COLUMN_4_5G
    else:
        FOLDER_NOTES_COLUMN = FOLDER_NOTES_COLUMN_5G

    # In this section, change the index depending about Releaseplan rows.
    baselineplanning = []
    for row in csv_reader:
        # Format CSV
        # NOTE: Review the date format in CSV File
        date = datetime.datetime.strptime(row[BUILD_DATE_COLUMN], "%m/%d/%Y")

        #For ALL
        d_week = row[WEEK_COLUMN]
        d_platform_label = row[PLATFORM_LABEL_COLUMN]
        d_pi_sprint = row[SPRINT_COLUMN]
        d_build_date = date.strftime("%Y-%m-%d")    # Format needed by the webservice
        d_modem_label = row[MODEM_LABEL_COLUMN]
        d_requirements_baseline = row[REQUIREMENTS_COLUMN]
        d_architecture_baseline = row[ARCHITECTURE_COLUMN]
        d_release_folder_notes = row[FOLDER_NOTES_COLUMN]

        #For M4 (limited by now)
        d_tvip_labels = row[TVIP_LABEL] if TVIP_LABEL else ""

        d_baselines = {}
        chipsets = list(FERMI_DICT[FERMI_LABEL].keys())
        chipsets.sort()     # make sure A35 always goes first
        for chipset in chipsets:
            if chipset not in d_baselines.keys():
                d_baselines[chipset] = {}
            d_baselines[chipset]["name"] = row[BASELINE_VERSION] if chipset == "A7_type" \
                else row[IMX8_BASELINE_VERSION]
            d_baselines[chipset]["version"] = d_baselines[chipset]["name"].split("-")[-1]
            d_baselines[chipset]["type"] = FERMI_DICT[FERMI_LABEL][chipset]

            # generate json
            json_dict = {
                "week": d_week,
                "platform_label": d_platform_label,
                "build_date": d_build_date,
                "pi_sprint": d_pi_sprint,
                "baseline": d_baselines[chipset]["name"],
                "modem_label": d_modem_label,
                "requirements_baseline": d_requirements_baseline,
                "architecture_baseline": d_architecture_baseline,
                "release_folder_notes": d_release_folder_notes,
                "baseline_type": d_baselines[chipset]["type"],
                "baseline_version": d_baselines[chipset]["version"]
            }

            # Check if the FERMI_LABEL has A35 chipset, eg. Conmod dont have A35 labels
            if FERMI_DICT[FERMI_LABEL].get("A35_type", None):
                # if "A35_type" in chipsets:
                json_dict["tvip_labels"] = d_tvip_labels
                json_dict["imx_releases_label"] = row[IMX8_BASELINE_VERSION]
                # d_baselines["A35_type"]["name"]
                json_dict["imx_releases_label_type"] = d_baselines["A35_type"]["type"] \
                # "otp-imx8-eb-sa515m-le-2-1-3.y"

            baselineplanning.append(json_dict)
            print(json.dumps(json_dict, sort_keys=False, indent=4))
            LINE_COUNT += 1

    print('Processed {} baselines for {}. \n'.format(LINE_COUNT, FERMI_LABEL))
    # if POST is enabled, the CSV data will send to the ReleasePlan
    if POST:
        MSG = "ReleasePlan Server: [{}]\nEnpoint: {}\nAre you sure? [YES/NO]: "
        isYes = input(MSG.format(SERVER_TO_DB, URI))
        if isYes == "YES":
            for baseline in baselineplanning:
                res = requests.post(URI, json=baseline)
                if res.status_code != 201:
                    print("{} \n {}".format(res.status_code, res.text))
                else:
                    print("{} Created for {}".format(res.status_code,
                                                     baseline.get("baseline", "None")))
            print("Total: {}".format(len(baselineplanning)))
