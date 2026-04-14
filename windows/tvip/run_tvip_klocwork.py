#!/usr/bin/python
'''
# *****************************************************************************
# *
# *  (c) 2020 - 2025 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:  run_tvip_klocwork.py
# *
# *   Description:  run Klocwork routines for TVIP branches.
# *
# ******************************************************************************
'''
import os as _os
import os.path as _path
import sys as _sys
import re as _re
import shutil as _shutil
import time as _time
import subprocess as _subprocess
WINDOWS_DIR = _path.abspath(_path.join(_path.dirname(__file__), "..\.."))
_sys.path.append(WINDOWS_DIR)
from datetime import date
from cmlib.util.util import header

KLOCWORK_VERSION = "21.4"
SCC_VERSION = "SCCWin10"
LOCAL_KLOCWORK = _path.join("C:\\", "klocwork")
KLOCWORK_USER = _path.join(LOCAL_KLOCWORK, "User", KLOCWORK_VERSION)
KLOCWORK_BMGR = _path.join(LOCAL_KLOCWORK, "BuildManager", KLOCWORK_VERSION)
REMOTE_KLOCWORK = r"\\zufs01p2.automotive-wan.com\cax_data\{}\klocwork".format(SCC_VERSION)
REMOTE_KLOCWORK_USER = r"{}\User\{}".format(REMOTE_KLOCWORK, KLOCWORK_VERSION)
REMOTE_KLOCWORK_BMGR = r"{}\BuildManager\{}".format(REMOTE_KLOCWORK, KLOCWORK_VERSION)
REPORT_HEADER_DETECTOR = _re.compile(r"-{50,}")
SIGNATURE_DETECTOR = _re.compile(r'\d+ \(Local\)')
APPDATA_PATH = _os.environ.get("APPDATA")
KW_LOCK_PATH = _path.join(APPDATA_PATH, "kw_working.lck")
KW_DOWNLOAD_LOCK_PATH = _path.join(APPDATA_PATH, "KW_DOWNLOAD.lck")
LAST_KW_DOWNLOAD_PATH = _path.join(APPDATA_PATH, "latest_kw_download.log")
TODAY_DATE_STR = str(date.today())

M4_KW_CONFIG = {
    "IGNORE_LIST":{
        "MICROSAR": ["ThirdParty", "BSW"],
        "TRESOS": ["EB_tresos","tools","conti-tvip-autogen", "generated"],
        "OSEK": [],
        "OSEK_BOOT": []
    },
    "BUILD_AREA":{
        "MICROSAR": ["TVIP", "tvip_microsar", "StartApplication", "Appl"],
        "TRESOS": ["package", "conti", "conti-tvip-eb", "tvip_eb", "util"],
        "OSEK": ["Vehicle_Micro"],
        "OSEK_BOOT": ["Vehicle_Micro"]
    },
    "BUILD_SCRIPT":{
        "MICROSAR": ["b.bat"],
        "TRESOS": ["tresos_kw.bat"],
        "OSEK": ["KW_build", "KW_tvip_build.bat"],
        "OSEK_BOOT": ["KW_build", "KW_tvip_rh850_build.bat"]
    },
    "PREPARE_SCRIPT":{
        "MICROSAR": [],
        "TRESOS": ["launch_cfg.bat&launch.bat /c make clean",
            "echo call launch_cfg.bat > tresos_kw.bat",
            "echo call launch.bat /c make -j 5 -O >> tresos_kw.bat"],
        "OSEK": [],
        "OSEK_BOOT": []
    }
}

def main():
    print("   run_tvip_klocwork.py")

    workspace = _path.abspath(_sys.argv[1])
    release_id = _sys.argv[2]
    baseline_name = _sys.argv[3]
    job_name = _sys.argv[4]
    klocwork_server = _sys.argv[5]
    klocwork_project = _sys.argv[6]
    ci_check = bool(int(_sys.argv[7]))

    if ci_check:
        gerrit_change_number = _sys.argv[8]
        gerrit_patchset_number = _sys.argv[9]
        gerrit_project = _sys.argv[10]

    dpass_url = "https://{}".format(klocwork_server)
    kw_check_path = _path.join(KLOCWORK_USER, "bin", "kwcheck.exe")
    ret_code = 0

    header("JENKINS ENVIRONMENT")
    print("WORKSPACE={}".format(workspace))
    print("RELEASE_ID={}".format(release_id))
    print("BASELINE_NAME={}".format(baseline_name))
    print("JOB_NAME={}".format(job_name))

    if ci_check:
        print("GERRIT_CHANGE_NUMBER={}".format(gerrit_change_number))
        print("GERRIT_PATCHSET_NUMBER={}".format(gerrit_patchset_number))
        print("GERRIT_PROJECT={}".format(gerrit_project))

    print("KLOCWORK_SERVER={}".format(klocwork_server))
    print("KLOCWORK_PROJECT={}".format(klocwork_project))

    if _re.search(r'TVIP_VUC_MICROSAR', klocwork_project):
        m4_kw_key = "MICROSAR"
    elif klocwork_project == "TVIP_VUC_TRESOS_XL":
        m4_kw_key = "TRESOS"
    elif klocwork_project == "TVIP_HTP":
        m4_kw_key = "OSEK"
    else:
        m4_kw_key = "OSEK_BOOT"

    #set build work path
    build_area = workspace
    for directory in M4_KW_CONFIG["BUILD_AREA"][m4_kw_key]:
        build_area = _path.join(build_area, directory)

    #set build script
    kw_build_script = build_area
    for script in M4_KW_CONFIG["BUILD_SCRIPT"][m4_kw_key]:
        kw_build_script = _path.join(kw_build_script, script)

    #set ignore patterns
    if len(M4_KW_CONFIG["IGNORE_LIST"][m4_kw_key]) > 0:
        kw_ignorefiles = []
        for pattern in M4_KW_CONFIG["IGNORE_LIST"][m4_kw_key]:
            kw_ignorefiles.append(_path.join("*", pattern, "*"))
        kw_ignorefiles = "-I {} ".format(",".join(kw_ignorefiles))
    else:
        kw_ignorefiles = ""

    print("Prepare local tools")
    if _klocwork_needs_update():
        _download_klocwork()

    print("==========================================================================")
    print("BASELINE_NAME={}".format(baseline_name))
    print("KLOCWORK_PROJECT={}".format(klocwork_project))
    print("KLOCWORK_SERVER={}".format(klocwork_server))
    print("KW_BUILD_SCRIPT={}".format(kw_build_script))
    print("WORKSPACE={}".format(workspace))
    print("==========================================================================")

    completed_process = _subprocess.run([_path.join(KLOCWORK_BMGR, "bin", "kwadmin.exe"), "--url",\
        dpass_url, "list-builds", klocwork_project], capture_output=True)

    if baseline_name in completed_process.stdout.decode("utf-8").splitlines():
        print("WARNING: {} IS ALREADY PRESENT IN {}".format(baseline_name, klocwork_server))
        exit(0)

    print("REMOVE PREVIOUS KW EXECUTIONS")

    while _path.exists(KW_LOCK_PATH):
        print("Another Klocwork instance is currently working. Waiting 1 minute to continue...")
        _time.sleep(60)
    with open(KW_LOCK_PATH, 'w') as kw_lockfile:
        kw_lockfile.write('\n')

    kw_pref_path = _path.join(_os.environ.get("USERPROFILE"), ".klocwork", ".preferences")
    kw_tables_path = _path.join(workspace, "kwtables")
    kwps_path = _path.join(workspace, ".kwps")
    kwlp_path = _path.join(workspace, ".kwlp")

    if _path.exists(kw_pref_path):
        _shutil.rmtree(kw_pref_path)
    if _path.exists(kw_tables_path):
        _shutil.rmtree(kw_tables_path)
    if _path.exists(kwps_path):
        _shutil.rmtree(kwps_path)
    if _path.exists(kwlp_path):
        _shutil.rmtree(kwlp_path)

    header("Generate Build Specification")
    print("> {} create --url {}/{} --verbose".format(kw_check_path, dpass_url, klocwork_project))
    code = _os.system("{} create --url {}/{} --verbose".format(kw_check_path, dpass_url,\
        klocwork_project))
    ret_code += code

    if ret_code:
        print("Error while initializating KW project, ret_code=$ret_code")

    #switch to build area
    _os.chdir(build_area)

    # run prepare commands on the build area
    if len(M4_KW_CONFIG["PREPARE_SCRIPT"][m4_kw_key]) > 0:
        for prep_cmd in M4_KW_CONFIG["PREPARE_SCRIPT"][m4_kw_key]:
            _os.system("{}".format(prep_cmd))

    #run with kwinject
    code = _os.system("{} -o {} {}{}".format(_path.join(KLOCWORK_USER, "bin", "kwinject.exe"),\
        _path.join(workspace, ".kwlp", "buildspec.txt"), kw_ignorefiles, kw_build_script))
    #switch back to workspace
    _os.chdir(workspace)

    header("START BUILD ANALYSIS")

    if ci_check:
        misra_codes = "MISRA.ASSIGN.OVERLAP,MISRA.BASE.VIRTUAL.NOTVIRTUAL,MISRA.CTOR.DYNAMIC," +\
            "MISRA.DTOR.DYNAMIC,MISRA.SPEC.ILL,MISRA.TRY.JUMP,MISRA.THROW.NULL," +\
            "MISRA.THROW.EMPTY,MISRA.CTOR.TRY.NON_STATIC,MISRA.DECL.EXCPT.SPEC,MISRA.DTOR.THROW," +\
            "MISRA.TERMINATE,MISRA.STRINGS.CONCAT,MISRA.SIZEOF.SIDE_EFFECT," +\
            "MISRA.BITFIELD.SIGNED,MISRA.BITFIELD.SIGNED.UNNAMED,MISRA.FUNC.UNMATCHED.PARAMS"
        kw_report_c_cpp = "kw_report_c_cpp"
        kw_report_misra_c = "kw_report_misra_c"
        kw_report = "kw_report"
        # Defer status was removed in order to let the developer continue with well know issues
        kw_status = '"Analyze,Fix"'
        baseline_doc_dir = _path.join(r"\\dpfs02p001", "didt6639", "TELEMATICS_PLATFORM",\
                                      "Jenkins", "Documents", release_id, job_name,\
                                      gerrit_change_number, gerrit_patchset_number)

        #Buildshare should be assembled from environment
        build_share = _path.join(r"\\dpfs02p001", "didt6639", "TELEMATICS_PLATFORM", "Jenkins",\
             "Builds", "ZUD6265G", job_name, gerrit_change_number, gerrit_patchset_number)

        print("Deleting previous klocwork contents...")
        for element in _os.listdir(workspace):
            if _re.match(r'kw_report.*|kw_build.log', element):
                if _path.isfile(element):
                    print("> python: os.remove({})".format(_path.join(workspace, element)))
                    _os.remove(element)
                else:
                    print("> python: shutil.rmtree({})".format(_path.join(workspace, element)))
                    _shutil.rmtree(element)

        print("> {} info".format(kw_check_path))
        code = _os.system("{} info".format(kw_check_path))

        print("> {} list-conf".format(kw_check_path))
        code = _os.system("{} list-conf".format(kw_check_path))

        header("Generate Reports: C and C++")
        print("{} run --verbose -F detailed -pd .kwlp -sd .kwps --report {}.txt ".format(\
            kw_check_path, kw_report_c_cpp) + "--output-encoding=UTF-8 --lang en --severity " +\
            '1,2,3 --status {} --taxonomy "C and C++"'.format(kw_status))
        code = _os.system("{} run --verbose -F detailed -pd .kwlp -sd .kwps --report {}.txt ".\
            format(kw_check_path, kw_report_c_cpp) + "--output-encoding=UTF-8 --lang en " +\
            '--severity 1,2,3 --status {} --taxonomy "C and C++"'.format(kw_status))
        print("{} list --verbose -F scriptable -pd .kwlp -sd .kwps --report {} ".format(\
            kw_check_path, kw_report_c_cpp) + "--output-encoding=UTF-8 --lang en --severity " +\
            '1,2,3 --status {} --taxonomy "C and C++"'.format(kw_status))
        code = _os.system("{} list --verbose -F scriptable -pd .kwlp -sd .kwps --report {} ".\
            format(kw_check_path, kw_report_c_cpp) + "--output-encoding=UTF-8 --lang en " +\
            '--severity 1,2,3 --status {} --taxonomy "C and C++"'.format(kw_status))

        header("Generate Reports: MISRA")
        print("{} list --verbose -F detailed -pd .kwlp -sd .kwps --report {}.txt ".format(\
            kw_check_path, kw_report_misra_c) + "--output-encoding=UTF-8 --lang en --status {} ".\
            format(kw_status) + '--taxonomy "MISRA C" --issue {}'.format(misra_codes))
        code = _os.system("{} list --verbose -F detailed -pd .kwlp -sd .kwps --report {}.txt ".\
            format(kw_check_path, kw_report_misra_c) + "--output-encoding=UTF-8 --lang en " +\
            '--status {} --taxonomy "MISRA C" --issue {}'.format(kw_status, misra_codes))
        print("{} list --verbose -F scriptable -pd .kwlp -sd .kwps --report {} ".format(\
            kw_check_path, kw_report_misra_c) + "--output-encoding=UTF-8 --lang en --status {} ".\
            format(kw_status) + '--taxonomy "MISRA C" --issue {}'.format(misra_codes))
        code = _os.system("{} list --verbose -F scriptable -pd .kwlp -sd .kwps --report {} ".\
            format(kw_check_path, kw_report_misra_c) + "--output-encoding=UTF-8 --lang en " +\
            '--status {} --taxonomy "MISRA C" --issue {}'.format(kw_status, misra_codes))

        #remove invalid modules
        header("Remove invalid/ignore module entries")
        for pattern in M4_KW_CONFIG["IGNORE_LIST"][m4_kw_key]:
            _clean_report(pattern, "{}.txt".format(kw_report_c_cpp), "detailed")
            _clean_report(pattern, kw_report_c_cpp, "scriptable")

        header("Concatenate reports")
        c_cpp_report_content = ""
        misra_report_content = ""

        with open("{}.txt".format(kw_report_c_cpp)) as c_cpp_report_file:
            c_cpp_report_content = c_cpp_report_file.read()

        with open("{}.txt".format(kw_report_misra_c)) as misra_report_file:
            misra_report_content = misra_report_file.read()

        with open("{}.txt".format(kw_report), "w") as kw_report_file:
            kw_report_file.write(c_cpp_report_content)
            kw_report_file.write(misra_report_content)

        print("{}.txt and {}.txt files concatenated in {}.txt".format(kw_report_c_cpp,\
            kw_report_misra_c, kw_report))

        header("Detailed Klocwork Reports")
        header("C/C++")
        print(c_cpp_report_content)
        header("MISRA")
        print(misra_report_content)

        c_cpp_report_content = ""
        misra_report_content = ""

        with open("{}".format(kw_report_c_cpp)) as c_cpp_report_file:
            c_cpp_report_content = c_cpp_report_file.read()
        kw_issues = len(c_cpp_report_content.splitlines())

        with open("{}".format(kw_report_misra_c)) as misra_report_file:
            misra_report_content = misra_report_file.read()
        kw_issues += len(misra_report_content.splitlines())

        with open("{}".format(kw_report), "w") as kw_report_file:
            kw_report_file.write(c_cpp_report_content)
            kw_report_file.write(misra_report_content)

        print("{} and {} files concatenated in {}".format(kw_report_c_cpp, kw_report_misra_c,\
            kw_report))

        if kw_issues:
            print("Klocwork issues found: {}".format(kw_issues))

        header("Promote build log")
        build_log = _path.join(workspace, ".kwlp", "workingcache", "tables", "build.log")
        properties_filepath = _path.join(workspace, "{}.properties".format(job_name))

        if _path.exists(build_log):
            _shutil.copyfile(build_log, _path.join(workspace, "kw_build.log"))
        else:
            print("{} could not be found".format(build_log))
            ret_code += 1

        print("Promoting to: {}".format(properties_filepath))

        try:
            properties_file = open(properties_filepath, "a")
            properties_file.write("KW_ISSUES={}\n".format(kw_issues))
        except:
            ret_code += 1

        header("COPYING REPORT")
        files = ["kw_report.txt", "kw_report_c_cpp.txt", "kw_report_misra_c.txt", "kw_build.log"]

        try:
            _os.makedirs(baseline_doc_dir, exist_ok=True)
            _os.makedirs(build_share, exist_ok=True)
        except OSError:
            raise

        for file in files:
            file_to_copy = _path.join(workspace, file)
            _shutil.copy(file_to_copy, build_share)
            _shutil.copy(file_to_copy, baseline_doc_dir)
    else:
        code = _os.system("{} --url {}/{} --tables-directory {} {} --incremental".format(_path.\
            join(KLOCWORK_BMGR, "bin", "kwbuildproject.exe"), dpass_url, klocwork_project, _path.\
            join(workspace, "kwtables"), _path.join(workspace, ".kwlp", "buildspec.txt")))
        code = _os.system("{} -verbose --url {} load --name {} {} {} --force".format(_path.join(\
            KLOCWORK_BMGR, "bin", "kwadmin.exe"), dpass_url, baseline_name, klocwork_project,\
            _path.join(workspace, "kwtables")))

    exit(ret_code)


def remove_lock():
    if _path.exists(KW_DOWNLOAD_LOCK_PATH):
        _os.remove(KW_DOWNLOAD_LOCK_PATH)

    if _path.exists(KW_LOCK_PATH):
        _os.remove(KW_LOCK_PATH)


def _klocwork_needs_update():
    # Download KW only once a day
    if _path.exists(LAST_KW_DOWNLOAD_PATH):
        with open(LAST_KW_DOWNLOAD_PATH) as last_kw_dl_file:
            if last_kw_dl_file.readline() != TODAY_DATE_STR:
                return True
    else:
        return True

    return False


def _download_klocwork():
    if not _path.exists(KW_DOWNLOAD_LOCK_PATH):
        with open(KW_DOWNLOAD_LOCK_PATH, 'w') as lockfile:
            lockfile.write('\n')

        try:
            if _path.exists(KLOCWORK_USER):
                _shutil.rmtree(KLOCWORK_USER)
            if _path.exists(KLOCWORK_BMGR):
                _shutil.rmtree(KLOCWORK_BMGR)

            _shutil.copytree(REMOTE_KLOCWORK_USER, KLOCWORK_USER)
            _shutil.copytree(REMOTE_KLOCWORK_BMGR, KLOCWORK_BMGR)

            with open(LAST_KW_DOWNLOAD_PATH, 'w') as last_kw_dl_file:
                last_kw_dl_file.write(TODAY_DATE_STR)
        except:
            raise
        finally:
            _os.remove(KW_DOWNLOAD_LOCK_PATH)

    while _path.exists(KW_DOWNLOAD_LOCK_PATH):
        print("Klocwork download in progress. Waiting 1 minute to continue...")
        _time.sleep(60)


def _clean_report(module, filepath, report_type="detailed"):
    cleaned_lines = list()

    if report_type == "detailed":
        current_header_index = 0
        removed_entries = 0
        valid_entry = True

        with open(filepath) as file:
            content = file.readlines()

        for current_index in range(len(content)):
            current_line = content[current_index]

            if REPORT_HEADER_DETECTOR.match(current_line):
                if current_header_index != current_index:
                    if valid_entry:
                        cleaned_lines.extend(content[current_header_index:current_index])
                        current_header_index = current_index
                    else:
                        current_header_index = current_index
                        valid_entry = True
            elif SIGNATURE_DETECTOR.match(current_line) and module in current_line:
                valid_entry = False
                removed_entries += 1

        # Actions for last entry and summary
        if valid_entry:
            cleaned_lines.extend(content[current_header_index:])
        else:
            cleaned_lines.extend(content[-2:]) # just summary

        # Correct the summary
        issue_summary = _re.search(r'(\d+)', content[-1])

        if issue_summary:
            total_issues = int(issue_summary.group(1)) - removed_entries
            cleaned_lines[-1] = _re.sub(r'\d+', str(total_issues), cleaned_lines[-1])
            cleaned_lines[-2] = _re.sub(r'\d+', str(total_issues), cleaned_lines[-2])

        cleaned_content = ''.join(cleaned_lines)

        with open(filepath, 'w') as file:
            file.write(cleaned_content)
    else:
        with open(filepath) as file:
            content = file.readlines()

        while len(content):
            if module in content[0]:
                dont_print = content.pop(0)
            else:
                cleaned_lines.append(content.pop(0))

        cleaned_content = ''.join(cleaned_lines)

        with open(filepath, 'w') as file:
            file.write(cleaned_content)


if __name__ == "__main__":
    try:
        main()
    finally:
        remove_lock()
