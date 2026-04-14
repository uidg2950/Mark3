# *****************************************************************************
# *
# *  (c) 2017 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename:
# *         rb_upload_package.py
# *
# *  Description:
# *         Script to create and activate a RedBend campaign as soon as the
# *         update packages are ready in the BELL pipeline
# *****************************************************************************

import json
import sys
import os
import re
import subprocess
from string import Template

# Variables
jenkins_version_name = sys.argv[1]  # sys.argv[1] = release
upd_file_path = os.path.realpath(sys.argv[2])  # sys.argv[2] = update_package_path
auth = os.path.join(os.path.expanduser('~'), '.credentials', 'rbpas.json')
rbr_jar = os.path.join(os.path.dirname(__file__), 'RBRequest.jar')

# Test if auth exist
if not os.path.isfile(os.path.relpath(auth)):
    sys.exit("ERROR: Not able to find rbpas.json")
elif not os.path.isfile(upd_file_path):
    sys.exit("ERROR: Not able to find {}".format(upd_file_path))

# JSON files
add_software_version = {
    "url": "api/v1.0/automotiveSoftware/addSoftwareVersion",
    "method": "POST",
    "body": {
        "longDescription": "Update for $jenkins_version_name",
        "shortDescription": "Update for $jenkins_version_name",
        "componentId": "78403546511268723716829882083504331973",
        "versionName": "$jenkins_version_name",
        "versionNumber": "auto",
        "estimatedUpdateTime": "3600",
        "releaseNotes": "My Release Notes",
        "status": "ComponentVersionStatus.Active"
    }
}

upload_update_package = {
    "url": "api/v1.0/updateFiles/upload",
    "method": "POST",
    "file": "$upd_file_path"
}

relate_upload_and_sw_version = {
    "url": "api/v1.0/updateFiles/addUpdate",
    "method": "POST",
    "body": {
        "resourceId": "$upd_resource_id",
        "componentId": "78403546511268723716829882083504331973",
        "targetComponentVersionId": "$sw_version_id"
    }
}

def write_json(json_template, substitution_dict):
    """ Write json file based on json_template
    :param json_template: name of the template to use
    :param substitution_dict: dict with data to substitute in the template
    :return:
    """
    # load json data
    json_data = Template(json.dumps(eval(json_template)))

    # data to substitute
    change = substitution_dict

    # do the substitution and write the json file
    result = json_data.substitute(change)
    file_out = open('{}.json'.format(json_template), 'w+')
    file_out.write(result)
    file_out.close()
    return os.path.relpath(file_out.name)


def run_rbrequest(json_file):
    decoded_resp = None
    retry_limit = 2
    f_null = open(os.devnull, 'w')
    try:
        for i in range(retry_limit):
            stderr_flag = f_null if i != retry_limit-1 else None    # retry_limit-1 is the top that 'i' can get.
            print("DEBUG: java -jar {} {} -c {}".format(rbr_jar, json_file, auth))
            response = subprocess.check_output("java -jar {} {} -c {}".format(rbr_jar, json_file, auth), shell=True,
                                               stderr=stderr_flag)
            decoded_resp = response.decode('utf-8')
            if "HTML Response Code: 200" in decoded_resp:
                break
    except:
        #Fixme: add specific exceptions as they are identified
        raise BaseException("Unexpected error, check the RedBend server availability")
    finally:
        f_null.close()
    if decoded_resp:
        return decoded_resp
    else:
        raise BaseException("Response from RedBend server empty. Software version could not be added!")


# Add software version
print("ADD SOFTWARE VERSION\n")
add_sw_dict = {"jenkins_version_name": jenkins_version_name}
add_sw_json_file = write_json("add_software_version", add_sw_dict)
add_sw_response = run_rbrequest(add_sw_json_file)
# Get sw_version_id from the response
try:
    sw_version_id = re.search(r'"id":"(\d+)"', add_sw_response).group(1)
except AttributeError:
    raise BaseException("sw_version_id not found in response: {}".format(add_sw_response))

print("sw_version_id: {}\n".format(sw_version_id))

# Upload update package
print("UPLOAD UPDATE PACKAGE\n")
upload_upd_package_dict = {"upd_file_path": upd_file_path}
upload_upd_package_json_file = write_json("upload_update_package", upload_upd_package_dict)
upload_upd_package_response = run_rbrequest(upload_upd_package_json_file)
# Get upd_resource_id from the response
upd_resource_id = re.search(r'<resourceId>(\d+)</resourceId>', upload_upd_package_response).group(1)
print("upd_resource_id: {}\n".format(upd_resource_id))

# Relate software version with uploaded package
print("RELATE SW PACKAGE TO SW VERSION\n")
relate_upload_and_sw_version_dict = {"upd_resource_id": upd_resource_id,
                                     "sw_version_id": sw_version_id}
relate_upload_and_sw_version_json_file = write_json("relate_upload_and_sw_version", relate_upload_and_sw_version_dict)
relate_upload_and_sw_version_response = run_rbrequest(relate_upload_and_sw_version_json_file)
print(relate_upload_and_sw_version_response)
