#!/usr/bin/python
# *****************************************************************************
# *
# *  (c) 2016 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: cli_query_parser.py
# *
# *  Description:  This python file provides the classes needed to browse
# *                change synergy database
# *  Revision History:
# *
# *   CR#   Author          Date        Description of Change(s)
# *   -----  ------------------------------------------------------------------
# *         A. Quintero     11/13/2014  init version, imported from history.py
# *         A. Quintero     11/27/2014  modified reg expression on parse_objects_from_delta
# *         A. Gutierrez    11/27/2014  added get_ftrs_from_cr_list and modified get_deta_tasks
# *         A. Gutierrez    12/01/2014  updated get_remaining_pr for the new tp_query
# *         A. Quintero     31/12/2014  Adding support for linux hosts
# *         A. Gutierrez    12/08/2015  cleaning code
# *         A. Quintero     01/29/2015  update parse_objects_from_delta to check obj release
# *         A. Gutierrez    02/19/2015  Updates for TVIP and new merge tracking approach
# *         A. Quintero     02/24/2015  Adding query get_pr_solved_by_user, get_objects_by_task
# *         A. Quintero     02/25/2015  Removing additional constructors for synergy_object
# *         A. Quintero     02/25/2015  get_pr_solved_by_user date_time_start, date_time_end
# *         A. Quintero     03/03/2015  Adding creation time to get_objects_by_task
# *         A. Quintero     03/05/2015  Code cleanup and delta baselines filters
# *         A. Gutierrez    03/20/2015  Updates to work on TP_HIGH release notes
# *         A. Gutierrez    04/16/2015  Updates to work on TP_HIGH combined release notes
# *         A. Gutierrez    05/05/2015  Quoting parameters in get_obj_difference
# *         A. Quintero     05/07/2015  Removing local sanitize method
# *         A. Quintero     05/11/2015  Cleaning code
# *         A. Gutierrez    05/01/2015  adding prs created query parser
# *         A. Quintero     08/13/2015  Fix for solved PRs
# *         A. Quintero     09/01/2015  Removing keys for not difference in obj
# *         A. Quintero     09/14/2015  Add get_later_related method
# *         A. Quintero     09/15/2015  Fixes for TP_Dpk#2261 findings
# *   2734  A. Quintero     12/17/2018  TVIP release area in SP shows empty or non-relevant results
# *   2986  A. Quintero     12/29/2018  include changes without tasks related
# *   3424  A. Quintero     01/06/2015  Findings for TP_HIGH_v03.14.00
# *   3492  A. Quintero     01/07/2016  Display a re-trigger link
# *   3631  A. Quintero     02/10/2016  Findings for TP_HIGH_v03.15.00
# *         E. Bernal       23/08/2016  add parser by test reference attribute
# *****************************************************************************
from cmlib.util import util
from cmlib.synergy.structures import *
from cmlib.synergy.query import *
from cmlib.util import sanitize


class cli_query_parser:
    """

    """
    """
    class for obtaining synergy data thru a synergy cli session
    """

    def __init__(self, aSynergy_session, aBaseline=None, aRelease=None):
        """
        initialize syergy_baseline object
        """

        self.iSynergy_session = aSynergy_session
        self.iSynergy_command = aSynergy_session.iSynergy_command
        self.iBaseline = aBaseline
        self.iRelease = aRelease

        # Used in queries
        self.internal_db = util.internal_db
        self.closed_state = util.closed_state
        self.composed_baselines = ['ETP/Base', 'ETP_Plus/Base', 'Tvip/1.0']

    def filter_baseline(self, published_baseline: str):
        published_baseline = sanitize.sanitizeString(published_baseline)
        tmp_baseline = published_baseline.split(self.iSynergy_command.iDb_id + "#")
        tmp_baseline = tmp_baseline[1].split(" ")[0]
        return tmp_baseline

    def get_delta_changes(self, aOlder_baseline):
        """
        gets array of delta changes (note: Linux client return a different format)
        """

        # set console msgs to trim CRs
        change_array = []
        print("GET_DELTA_CHANGES: {0} {1}".format(aOlder_baseline, self.iBaseline))
        if self.iBaseline != aOlder_baseline:
            if os.name == 'posix':  # UNIX
                offset = 1
                CHANGE_TRIM_MSJ_START = "Change Requests only in Baseline {0}:".format(self.iBaseline)
                CHANGE_TRIM_MSJ_END = "Change Requests in both Baseline {0} and {1}:".format(aOlder_baseline,
                                                                                             self.iBaseline)
            else:  # NT (Windows)
                offset = 2
                CHANGE_TRIM_MSJ_START = "Change requests not included in Baseline '{0}' and included in Baseline '{1}'".format(
                    aOlder_baseline, self.iBaseline)
                # this is only adding the fully included, not the partially
                CHANGE_TRIM_MSJ_END = "Change requests fully included in Baseline '{0}' and partially included in Baseline '{1}'".format(
                    aOlder_baseline, self.iBaseline)


            #get and parse synergy compare output
            q_changes = self.iSynergy_command.query_changes(aOlder_baseline, self.iBaseline)
            changes_lines = q_changes.splitlines()
            changes_start = changes_lines.index(CHANGE_TRIM_MSJ_START)
            changes_end = changes_lines.index(CHANGE_TRIM_MSJ_END)
            change_list = changes_lines[changes_start + offset: changes_end - 1]

            # Get array of synergy_change objects
            for change_string in change_list:
                change_string = sanitizeString(change_string)
                if os.name == 'posix':  # to remove the 'Partially' or 'Fully' word
                    filer_string = change_string.split(' ')
                    change_string = ''.join(s + ' ' for s in filer_string[:-1])

                temp_change = synergy_change(change_string)
                change_array.append(temp_change)
        else:
            print("Baselines are the same, no delta changes available")

        print("CHANGES:")
        if len(change_array) > 0:
            for change in change_array:
                print(change)
        else:
            print("\tNo changes available")
        return change_array

    def get_mixed_changes(self, aOlder_baseline):
        """
        gets array of delta changes
        """

        # set console msjs to trim CRs
        MIXED_TRIM_MSJ_START = "Change requests partially included in both Baseline '{0}' and Baseline '{1}'".format(
            aOlder_baseline, self.iBaseline)
        MIXED_TRIM_MSJ_END = "Change requests included in Baseline '{0}' and not included in Baseline '{1}'".format(
            aOlder_baseline, self.iBaseline)

        #get and parse synergy compare output
        q_changes = self.iSynergy_command.query_changes(aOlder_baseline, self.iBaseline)
        mixchanges_lines = q_changes.splitlines()
        mixchanges_start = mixchanges_lines.index(MIXED_TRIM_MSJ_START)
        mixchanges_end = mixchanges_lines.index(MIXED_TRIM_MSJ_END)
        return mixchanges_lines[mixchanges_start + 2:mixchanges_end]

    def get_delta_tasks(self, aOlder_baseline, getCrs=False):
        """
        gets array of delta tasks
        """

        # set console msjs to trim CRs
        tasks_list = []  #contains the plain-text tasks
        tasks_array = []  #contains the task objects

        print("GET_DELTA_TASKS: {0} {1}".format(aOlder_baseline, self.iBaseline))
        if (self.iBaseline != aOlder_baseline):
            TASK_TRIM_MSJ_START = "Tasks only in Baseline {0}".format(self.iBaseline)
            TASK_TRIM_MSJ_END = "Tasks in both Baseline {0} and {1}".format(aOlder_baseline, self.iBaseline)

            if os.name == 'posix':  #UNIX
                TASK_TRIM_MSJ_START = TASK_TRIM_MSJ_START + ":"
                TASK_TRIM_MSJ_END = TASK_TRIM_MSJ_END + ":"

            #get and parse synergy compare output
            q_tasks = self.iSynergy_command.query_tasks(aOlder_baseline, self.iBaseline)
            tasks_lines = q_tasks.splitlines()

            #Seems that linux host doesn't return the column headers
            if os.name == 'posix':
                offset = 1
            else:
                offset = 2

            #validation
            if (self.iBaseline != aOlder_baseline):
                tasks_start = tasks_lines.index(TASK_TRIM_MSJ_START)
                tasks_end = tasks_lines.index(TASK_TRIM_MSJ_END)
                tasks_list = tasks_lines[tasks_start + offset:tasks_end - 1]

            #get array of synergy_task objects
            for task_string in tasks_list:
                #synergy_task split the infro from spaces...
                temp_task = synergy_task(task_string)
                if ((getCrs == True) and (temp_task.get_number() != None)):
                    #get CR list for every task
                    cr_list = []
                    out_task_details = self.iSynergy_command.query_task_number(temp_task.get_number())

                    for out_task_detail in out_task_details.splitlines():
                        task_details_list = out_task_detail.split(" || ")
                        # Blank space causing problems
                        one_cr_in_objects = task_details_list[-1]
                        one_cr_in_objects = one_cr_in_objects.strip()
                        if len(one_cr_in_objects.split(",")) > 1:
                            for cr_in_list in one_cr_in_objects.split(","):
                                if cr_in_list not in cr_list:
                                    cr_list.append(cr_in_list)
                        else:
                            if (one_cr_in_objects not in cr_list):
                                cr_list.append(one_cr_in_objects)

                    temp_task.set_cr(cr_list)

                #add task to list
                tasks_array.append(temp_task)
        else:
            print("Baselines are the same, no delta changes available")
        return tasks_array

    def get_objects_by_task(self, a_task: synergy_task):
        out_object_list = self.iSynergy_command.query_object_by_task(a_task.get_object_spec())
        out_object_lines = out_object_list.splitlines()

        # valid_types = ["Rhaps", "admin", "asm", "attype", "bitmap", "bstype", "c++", "csrc", "css", "cvtype",
        #                "dcmdbdef", "dtd", "incl", "lsrc", "makefile", "mcomp", "model", "perl", "shsrc", "symlink",
        #                "tset", "xml", "ysrc", "ascii"]

        invalid_types = ["folder", "dir", 'binary', "baseline", "executable", "folder_temp", "gif", "html", "jar",
                         "java", "problem", "process_rule", "processdef", "project", "project_grouping", "releasedef",
                         "saved_query", "shared_library", "jpeg", "library", "task"]

        invalid_projects = ['tools']

        object_list = []
        for object_string in out_object_lines:
            objectname, project, created = object_string.split(" || ")
            project = sanitizeString(project)
            if project.lower() in invalid_projects:
                print("INFO: Skipping project [{0}]".format(project))
            else:
                synergy_obj = synergy_object(objectname)
                if synergy_obj.get_type() in invalid_types:
                    print("INFO: Skipping type [{0}] from {1}".format(synergy_obj.get_type(), synergy_obj))
                else:
                    synergy_obj.set_create_time(created)
                    object_list.append(synergy_obj)

        return object_list

    def parse_objects_from_delta(self, aList_of_objects, skip_dir=True):
        """
        get object from list of objects in text
        format expected is: OBJECT_NAME-VERSION STATUS OWNER RELEASE WEEK_DAY MONTH  DAY TIME YEAR
            e.g: LLD_PIT_RTI_Device.h-6 released g10364 Vehicle_Micro/1.0 Thu May  8 16:56:18 2014
        """
        print("\nPARSE_OBJECTS_FROM_DELTA\n")
        parsed_objects = []
        for single_line in aList_of_objects:
            single_line = sanitize.sanitizeString(single_line)
            info_list = single_line.split(" ")
            obj_name = info_list[0]
            obj_status = info_list[1]
            obj_author = info_list[2]
            obj_release = info_list[3]
            obj_version_info = obj_name.split("-")
            # Update: we found filenames with hyphens included
            obj_version = obj_version_info.pop()
            obj_file_name = '-'.join(name for name in obj_version_info)
            db_id = self.iSynergy_session.get_db_id()

            regex = r'^(%s#)?\d+[.\d]*$' % db_id    # match: 14, TP_Dpk#14, TP_Dpk#14.13.1, TP_Dpk#014..1
            if re.search(regex, obj_version) and obj_release == self.iRelease:
                # Currently we're limited to compare objects with the same release as the baseline release_id
                item_id = self.iSynergy_command.query_object_id(obj_file_name, obj_author, obj_version, obj_status)

                item_id_list = item_id.split(" ")
                obj_id = item_id_list[0]
                obj_task = item_id_list[1]
                obj_id_list = obj_id.split(":")
                obj_type = obj_id_list[1]
                obj_instance = obj_id_list[2]

                # skip finding path if no needed
                obj_root = "<void>"
                if (obj_type != "dir") or ((obj_type == "dir") and (not skip_dir)):
                    item_usage = self.iSynergy_command.query_find_use(obj_id)
                    item_usage_list = item_usage.splitlines()
                    if os.name == 'posix':
                        item_usage_list.pop(1)  # Linux we have "Projects:"
                    obj_root = (item_usage_list[1].split("-"))[0]
                    obj_root = sanitize.sanitizeString(obj_root)
                    an_obj = synergy_object(
                        obj_root, obj_file_name, obj_version,
                        obj_type, obj_instance, obj_release,
                        obj_task, obj_author)
                    an_obj.set_spec(obj_id)
                    parsed_objects.append(an_obj)
        return parsed_objects

    def get_delta_objects(self, aOlder_baseline, getCrs=False):
        """
        gets array of delta objects
        """

        print("GET_DELTA_OBJECTS BETWEEN: {0} {1}".format(aOlder_baseline, self.iBaseline))
        # Set console messages to trim CRs
        NEW_OBJ_TRIM_START = "Objects only in Baseline {0}".format(self.iBaseline)
        OLD_OBJ_TRIM_START = "Objects only in Baseline {0}".format(aOlder_baseline)
        DELTA_OBJ_TRIM_END = "Objects in both Baseline {0} and {1}".format(aOlder_baseline, self.iBaseline)

        if os.name == 'posix':  # UNIX
            NEW_OBJ_TRIM_START += ":"
            OLD_OBJ_TRIM_START += ":"
            DELTA_OBJ_TRIM_END += ":"

        # get and parse synergy compare output
        if aOlder_baseline == self.iBaseline:
            print('Baselines are the same, no diff calculated')
            return_value = [None, None]
        else:
            q_objects = self.iSynergy_command.query_objects(aOlder_baseline, self.iBaseline)
            obj_lines = q_objects.splitlines()
            new_obj_start = obj_lines.index(NEW_OBJ_TRIM_START)
            old_obj_start = obj_lines.index(OLD_OBJ_TRIM_START)
            delta_obj_end = obj_lines.index(DELTA_OBJ_TRIM_END)

            # Seems that linux host doesn't return the column headers
            if os.name == 'posix':  #UNIX
                offset = 1
            else:
                offset = 2

            new_obj_lines = obj_lines[new_obj_start + offset: delta_obj_end - 1]
            old_obj_lines = obj_lines[old_obj_start + offset: new_obj_start - 1]

            old_objects = self.parse_objects_from_delta(old_obj_lines)
            new_objects = self.parse_objects_from_delta(new_obj_lines)

            return_value = [old_objects, new_objects]

        return return_value

    def get_delta_tasks_console(self, aOlder_baseline):
        """
        get_delta_tasks_console
        """

        # set console msjs to trim CRs
        TASK_TRIM_MSJ_START = "Tasks only in Baseline {0}".format(self.iBaseline)
        TASK_TRIM_MSJ_END = "Tasks in both Baseline {0} and {1}".format(aOlder_baseline, self.iBaseline)

        # Get and parse synergy compare output
        q_tasks = self.iSynergy_command.query_tasks(aOlder_baseline, self.iBaseline)
        tasks_lines = q_tasks.splitlines()
        tasks_start = tasks_lines.index(TASK_TRIM_MSJ_START)
        tasks_end = tasks_lines.index(TASK_TRIM_MSJ_END)
        return tasks_lines[tasks_start + 2:tasks_end - 1]

    def get_delta_baselines_history(self, aOlder_baseline):
        """
        get array of baseline history
        """

        temp_baselines = []
        bl_history = self.iSynergy_command.query_history(self.iRelease, Sorted=True)
        published_baselines_lines = bl_history.splitlines()
        published_baseline_name = list(map(self.filter_baseline, published_baselines_lines))

        for i, published_baseline in enumerate(published_baseline_name):
            if aOlder_baseline.split("#")[-1] in published_baseline:  # Remove the prefix
                oldest_bl_index = i
                break
        else:
            oldest_bl_index = 0

        target_bl_index = published_baseline_name.index(self.iBaseline.split("#")[-1])

        published_baselines_lines = published_baselines_lines[oldest_bl_index:target_bl_index + 1]
        for bl_line in published_baselines_lines:
            baseline = synergy_baseline(bl_line)
            temp_baselines.append(baseline)
            print(baseline)

        return temp_baselines

    def get_delta_baselines(self, aOlder_baseline):
        """
        get array of baselines in history
        """

        bl_history = self.iSynergy_command.query_history(self.iRelease)
        published_baselines = bl_history.splitlines()
        oldest_bl_index = 0
        target_bl_index = 0
        bl_index = 0
        bl_hist = []

        for published_baseline in published_baselines:
            temp_split = published_baseline.split(self.iSynergy_command.iDb_id + "#")
            temp_split = temp_split[1].split(" ")

            if ((len(bl_hist) > 0) and (target_bl_index == 0)):
                bl_hist.append(temp_split[0])
            if (temp_split[0] == (aOlder_baseline.split(self.iSynergy_command.iDb_id + "#"))[1]):
                oldest_bl_index = bl_index
                bl_hist.append(temp_split[0])
            if (temp_split[0] == (self.iBaseline.split(self.iSynergy_command.iDb_id + "#"))[1]):
                target_bl_index = bl_index + 1
                bl_hist.append(temp_split[0])
                break
            bl_index += 1

        return bl_hist

    def get_baselines_from_release(self):
        """
        get array of baselines sorted by creation date
        """

        bl_history = self.iSynergy_command.query_history_sorted(self.iRelease)
        published_baselines = bl_history.splitlines()
        # This array contains the baseline lists without the 'release'
        baseline_filtered = []

        for published_baseline in published_baselines:
            tmp_baseline = published_baseline.split('#')[-1]
            # remove whitespaces
            tmp_baseline = tmp_baseline.strip()
            baseline_filtered.append(tmp_baseline)

        return baseline_filtered

    def get_task_first_use(self, aTask):
        """
        return baseline name of first use for the provided task
        """

        offset = 2 if os.name == 'posix' else 1  # Avoids "Baseline" word header
        out_use = self.iSynergy_command.query_task_use(aTask)
        out_list = out_use.splitlines()
        out_list = out_list[offset:]

        first_baseline = "<void>"
        # Task not used in baselines <Task is not used in scope.>

        for i in range(len(out_list)):
            #split after DB indication
            baseline = out_list[i].split(self.iSynergy_command.iDb_id + "#")
            baseline = baseline[1].split(":")  #get baseline name

            #save first baseline even if its a merge baseline
            if (i == 0):
                first_baseline = baseline[0]

            baseline_name = baseline[0].split(".")
            #return first formal baseline as first baseline if availabe
            #make sure baseline is not candidate or test BASELINE_NAME_VMM.mm.bb
            if (len(baseline_name[-1]) == 2):
                return baseline[0]

        return first_baseline

    def get_task_by_cr(self, a_change: synergy_change):
        # offset = 2 if os.name == 'posix' else 1  #Avoids "Baseline" word header
        out_task_list = []
        # TODO Maybe this filter can be applied in the CR stage
        # but we don't have control over CR creation. Instead we put the synopsis on the tasks
        excluded_tasks = ["integration task", "integrating changes"]
        out_list_list = self.iSynergy_command.query_task_by_cr(a_change.get_object_spec())
        out_list_lines = out_list_list.splitlines()

        for task_string in out_list_lines:
            temp_task = synergy_task(task_string, split_pipes=True)
            header = temp_task.get_head()
            for excluded in excluded_tasks:
                if excluded in header.lower():
                    print("WARNING: Skipping task {0} {1}".format(temp_task.get_object_spec(), header))
                    break
            else:
                out_task_list.append(temp_task)

        return out_task_list

    def get_ftrs_from_baseline(self, aBaseline):
        """
        gets list of FTRs from an array of baseline names. limited to free_string_c within 63 characters
        """

        out_ftr = self.iSynergy_command.query_free_string_bl(aBaseline)
        out_ftr = re.sub("\n", "", out_ftr)
        ftrs = []
        for free_string_list in out_ftr.splitlines():
            ftrs.append(synergy_ftr(free_string_list))

        return ftrs

    def get_ftrs_from_cr_list(self, aCr_list):
        """
        gets list of FTRs from an array of crs
        """

        ftrs = []
        cr_name_list = []
        for cr in aCr_list:
            cr_name_list.append("{0}#{1}".format(cr.get_db(), cr.get_number()))

        if len(cr_name_list) > 0:
            out_ftr = self.iSynergy_command.query_free_string_cr_list(cr_name_list)
            for free_string_list in out_ftr.splitlines():
                ftrs.append(synergy_ftr(free_string_list))
        else:
            print("CR list for FTR generation is empty")

        return ftrs

    def get_pr_solved_info(self, aPlatform_name, aModule_list=[]):
        """
        gets list of PRs solved for a baseline and platform name
        """

        temp_pr_list = []
        if not aModule_list:
            out_solved_pr = self.iSynergy_command.query_solved_pr(aPlatform_name, test_as_solved=True)
        else:
            out_solved_pr = self.iSynergy_command.query_solved_pr_per_module(aPlatform_name, aModule_list, test_as_solved=True)

        for solved_pr in out_solved_pr.splitlines():
            solved_pr = sanitizeString(solved_pr)
            pr_info = solved_pr.split(" || ")

            change_request = pr_info[0]
            change_request_status = pr_info[1]
            severity = pr_info[3]
            free_string_c_list = pr_info[4].split(',')
            free_string_b = pr_info[5]
            problem_synopsis = pr_info[6]

            cr_name = change_request
            cr_db, cr_name = cr_name.split("#")

            # Decide if PR is related to current baseline
            for free_string_c in free_string_c_list:
                if free_string_c in self.iBaseline:
                    # Set FTR info
                    temp_ftrs = synergy_ftr()
                    temp_ftrs.set_bl(free_string_c)
                    temp_ftrs.set_cr(cr_name)
                    temp_ftrs.set_db(cr_db)
                    temp_ftrs.set_name(free_string_b)

                    # Set PR info
                    temp_pr = synergy_change()
                    temp_pr.set_db(cr_db)
                    temp_pr.set_number(cr_name)
                    temp_pr.set_status(change_request_status)
                    temp_pr.set_severity(severity)
                    temp_pr.add_ftr(temp_ftrs)
                    temp_pr.set_head(problem_synopsis)

                    if temp_pr not in temp_pr_list:
                        temp_pr_list.append(temp_pr)
                    else:
                        print("Avoid duplicate PR solved: {}".format(temp_pr))

        return temp_pr_list

    def get_pr_solved_by_user(self, user_id, date_time_start=None, date_time_end=None, test_as_solved=False):
        temp_pr_list = []
        out_solved_pr = self.iSynergy_command.query_solved_pr_by_user(user_id, date_time_start, date_time_end, test_as_solved)
        out_solved_pr_lines = out_solved_pr.splitlines()

        for solved_pr in out_solved_pr_lines:
            solved_pr = sanitize.sanitizeString(solved_pr)
            pr_info = [ solved_pr.strip() for solved_pr in solved_pr.split(' || ')]

            # Create a temp_pr tho hold and parse the information
            problem_report = synergy_change()
            problem_report.set_object_spec(pr_info[0])
            problem_report.set_db(pr_info[1].split("#")[0])
            problem_report.set_number(pr_info[1].split("#")[1])
            problem_report.set_test_date(pr_info[2])
            problem_report.set_head(pr_info[3])
            problem_report.set_platform_module_version(pr_info[4])
            problem_report.set_status(pr_info[5])

            buildspec = problem_report.get_object_spec()
            attachment_list = self.iSynergy_command.query_cr_attachment(buildspec)
            attachment_list = attachment_list.splitlines()
            problem_report.set_attachment(attachment_list)

            temp_pr_list.append(problem_report)

        return temp_pr_list

    def get_any_pr_solved_info(self, aPlatform_name):
        """
        gets list of PRs solved for a baseline and platform name
        """

        out_solved_pr = self.iSynergy_command.query_solved_pr(aPlatform_name)
        out_solved_pr_lines = out_solved_pr.splitlines()

        temp_pr_list = []

        for solved_pr in out_solved_pr_lines:
            # remove unnecessary spaces
            solved_pr = re.sub("\s+", " ", solved_pr)
            pr_info = solved_pr.split(' || ')

            # decide if PR is related to current baseline
            temp_pr = synergy_change()
            cr_name = pr_info[0]
            cr_name_list = cr_name.split("#")
            temp_ftrs = synergy_ftr()
            temp_ftrs.set_bl(pr_info[4])
            temp_ftrs.set_cr(cr_name_list[1])
            temp_ftrs.set_db(cr_name_list[0])
            temp_ftrs.set_name(pr_info[5])

            temp_pr.set_db(cr_name_list[0])
            temp_pr.set_number(cr_name_list[1])
            temp_pr.set_status(pr_info[1])
            temp_pr.set_severity(pr_info[3])
            temp_pr.add_ftr(temp_ftrs)

            temp_pr.set_head(pr_info[6])
            temp_pr.set_test_date(pr_info[7])
            temp_pr.set_solved_date(pr_info[8])
            temp_pr.set_analysis_date(pr_info[9])
            temp_pr_list.append(temp_pr)

        return temp_pr_list

    def get_remaining_pr(self, aPlatform_name, aModule_list=[], test_as_closed=True):
        """Get the list off all the open PR based on a platform

        :param aPlatform_name:
        :param aModule_list:
        :rtype : list
        """

        problem_report_list = []
        open_problem_query_txt = self.iSynergy_command.query_open_pr(aPlatform_name, self.iSynergy_command.iDb_id, aModule_list, test_as_closed)

        for remaining_txt in open_problem_query_txt.splitlines():
            problem_report = synergy_change()
            pr_info_list = remaining_txt.split(" || ")
            pr_info_list = [sanitize.sanitizeString(s) for s in pr_info_list]

            problem_report_name = pr_info_list[0]
            problem_report.set_db(problem_report_name.split("#")[0])
            problem_report.set_number(problem_report_name.split("#")[1])

            problem_report.set_status(pr_info_list[1])
            problem_report.set_severity(pr_info_list[2])
            problem_report.set_module(pr_info_list[3])
            problem_report.set_head(pr_info_list[4])
            problem_report.set_creation_date(pr_info_list[5])
            problem_report.set_ft_planned_for_release(pr_info_list[6])
            problem_report.set_platform_module_version(pr_info_list[7])

            problem_report_list.append(problem_report)

        return problem_report_list

    def get_remaining_cr(self, aPlatform_name):
        """
        gets list of CRs remaining
        """

        out_missing_cr = self.iSynergy_command.query_remaining_open_cr(aPlatform_name, self.iSynergy_command.iDb_id)
        temp_cr_list = []

        for remaining in out_missing_cr.splitlines():
            temp_cr = synergy_change()
            pr_info_list = remaining.split(" || ")

            cr_name_list = pr_info_list[0].split("#")
            temp_cr.set_db(cr_name_list[0])
            temp_cr.set_number(cr_name_list[1])
            temp_cr.set_status(pr_info_list[1])
            temp_cr.set_severity(pr_info_list[2])
            temp_cr.set_module(pr_info_list[3])
            temp_cr.set_head(pr_info_list[4])

            temp_cr_list.append(temp_cr)

        return temp_cr_list

    def get_cr_info(self, cr_id, Extended=False):
        """Returns a list of a change_request information

        :param cr_id:
        :type cr_id: str
        :param Extended:
        :type Extended: bool
        :return: A list containing information of the ticket
        """

        out_cr_info = self.iSynergy_command.query_cr_info(cr_id, Extended)
        cr_info_list = out_cr_info.split(" || ")
        return [sanitize.sanitizeString(s) for s in cr_info_list]

    def get_obj_difference(self, Object_a, Object_b):
        """
        gets comparsion on two baselines based on objects composing them
        """
        if os.name == 'posix':
            Object_a = '\'{}\''.format(Object_a)
            Object_b = '\'{}\''.format(Object_b)

        if (Object_a == Object_b):
            file_output = self.iSynergy_command.query_obj_content(Object_a)
            file_output_len = len(file_output.splitlines())
            out_obj_difference = '0a1,{}'.format(file_output_len)  #  0a1,41
        else:
            out_obj_difference = self.iSynergy_command.query_obj_difference(Object_a, Object_b)
        return out_obj_difference

    def get_id_workload(self, aId):
        """
        gets list of CRs/PRs assigned to an ID
        returns list: [[change_request, request_type, change_request_status, severity, owner,
                            analysis_responsible, crpr_supervisor, problem_synopsis], ...]
        """

        id_workload = self.iSynergy_command.query_user_workload(aId)
        all_tasks = []
        if id_workload != "\n":
            for id_work_task in id_workload.splitlines():
                id_workload_list = id_work_task.split(" || ")
                all_tasks.append(id_workload_list)
        else:
            print("id_workload is new_line")

        return all_tasks

    def get_bl_release(self, aBaseline_name):
        """
        Return baseline's release
        """

        release = self.iSynergy_command.query_bl_release(aBaseline_name)
        release = re.sub("\n", "", release)

        return release

    def get_composing_delta_baselines(self, release, project_baseline, oldest_baseline=None):
        """
        Returns list with baselines composing the project baseline
        returns list: [[<release>,<prev_baseline>,<latest_baseline>],[<...]]
        """
        # get previous released baseline
        delta_baselines = []

        if oldest_baseline:
            last_bl_released = sanitizeString(oldest_baseline)
        else:
            baselines_released = self.iSynergy_command.query_released_history(release)
            last_bl_released_list = baselines_released.splitlines()
            # Inspect even if target baseline has not been released
            last_bl_released = last_bl_released_list[-1]  # ETP_Plus-TP_Dpk#ETP_PLUS_V02.06.01:project:ETP_Dpk#1
            last_bl_released = last_bl_released.split(':')[0]  # ETP_Plus-TP_Dpk#ETP_PLUS_V02.06.01
            last_bl_released = last_bl_released.split('-')[-1]  # TP_Dpk#ETP_PLUS_V02.06.01
            last_bl_released = sanitizeString(last_bl_released)

            if last_bl_released == project_baseline:
                last_bl_released = last_bl_released_list[-2]  # ETP_Plus-TP_Dpk#ETP_PLUS_V02.06.01:project:ETP_Dpk#1
                last_bl_released = last_bl_released.split(':')[0]  # ETP_Plus-TP_Dpk#ETP_PLUS_V02.06.01
                last_bl_released = last_bl_released.split('-')[-1]  # TP_Dpk#ETP_PLUS_V02.06.01

            last_bl_released = sanitizeString(last_bl_released)  # Remove extra spaces

        old_bl_index_tag = "Objects in both Baseline {0} and {0}".format(last_bl_released)
        new_bl_index_tag = "Objects in both Baseline {0} and {0}".format(project_baseline)

        if os.name == 'posix':
            old_bl_index_tag += ":"
            new_bl_index_tag += ":"

        previous_baselines_obj = self.iSynergy_command.query_objects(last_bl_released, last_bl_released)
        new_baselines_obj = self.iSynergy_command.query_objects(project_baseline, project_baseline)

        # Seems that linux host doesn't return the column headers
        offset = 2 if os.name == 'posix' else 3

        previous_baselines_obj_list = previous_baselines_obj.splitlines()
        if len(previous_baselines_obj_list) > 0:
            pbolis = previous_baselines_obj_list.index(old_bl_index_tag) + offset

            previous_baselines_obj_list = previous_baselines_obj_list[pbolis:len(previous_baselines_obj_list)]
            for object_in_list in previous_baselines_obj_list:
                object_in_list = re.sub("\s+", " ", object_in_list)
                obj_properties = object_in_list.split(" ")
                # Since we just want to get the delta between projects,
                # not baselines verify that the object being analized is a
                # sub-project and not a regular object
                display_name = obj_properties[0]
                release_id = obj_properties[3]

                if util.baseline_pattern.match(display_name):
                    if release in self.composed_baselines:
                        baseline_name = display_name.split('-')[1]
                        baseline_name = baseline_name.split(':')[0]
                        delta_baselines.append([release_id, baseline_name, None])

        new_baselines_obj_list = new_baselines_obj.splitlines()
        nbolin = new_baselines_obj_list.index(new_bl_index_tag) + offset
        new_baselines_obj_list = new_baselines_obj_list[nbolin:len(new_baselines_obj_list)]
        index = 0
        for object_in_list in new_baselines_obj_list:
            obj_properties = object_in_list.split(" ")
            # Since we just want to get the delta between projects,
            # not baselines verify that the object being analized is a
            # sub-project and not a regular object
            display_name = obj_properties[0]

            if util.baseline_pattern.match(display_name):
                if release in self.composed_baselines:
                    baseline_name = ((obj_properties[0]).split('-'))[1]
                    baseline_name = (baseline_name.split(':'))[0]
                    delta_baselines[index][2] = baseline_name
                    index += 1

        return delta_baselines

    def get_previous_object_with_different_change(self, aObject: synergy_object):

        out_obj_specs = self.iSynergy_command.query_get_item_history(aObject.get_spec())
        # Filter output unnecessary on linux but skipping extra code
        out_obj_parsed = [line.split('||') for line in out_obj_specs.splitlines() if " || " in line]

        # remove the current obj_spec from the list and all future versions.
        index = -1
        for spec, cr in reversed(out_obj_parsed):
            if sanitize.sanitizeString(spec) != aObject.get_spec():
                index -= 1
            else:
                break

        the_object = aObject
        the_object.set_change(out_obj_parsed[index][-1])

        out_obj_parsed = out_obj_parsed[:index]
        for obj_spec, obj_cr in reversed(out_obj_parsed):
            to_compare = synergy_object(obj_spec)
            to_compare.set_change(obj_cr)
            if the_object.get_change() != to_compare.get_change():
                return [to_compare, the_object]

        print("INFO: Not difference found for '{}', using an empty file to compare".format(the_object.get_spec()))
        return [the_object, the_object]

    def get_features(self, aFeature_ID, aMaturity_lvl_list, aRelease="") -> list():
        """

        :param aFeature_ID:
        :param aMaturity_lvl_list:
        :param aRelease:
        :return:
        """
        features = self.iSynergy_command.query_features(aFeature_ID, aMaturity_lvl_list, aRelease)
        # DB#NO || TYPE || STATUS || VARIANT || SYNOPSIS || SPECIFICATION || PLANNED_REL || IN_REL

        feature_list = []
        for feature_txt in features.splitlines():
            temp_cr = synergy_change()
            feature_info = feature_txt.split(" || ")
            cr_name_list = feature_info[0].split("#")
            temp_cr.set_db(cr_name_list[0])
            temp_cr.set_number(cr_name_list[1])
            temp_cr.set_request_type(feature_info[1])
            temp_cr.set_status(feature_info[2])
            temp_cr.set_ft_variant(feature_info[3])
            temp_cr.set_head(feature_info[4])
            temp_cr.set_ft_specification(feature_info[5])
            temp_cr.set_ft_planned_for_release(feature_info[6])
            temp_cr.set_ft_test_int_build_vers(feature_info[7])
            print(temp_cr)
            feature_list.append(temp_cr)

        return feature_list

    def get_features_major(self, aFeature_ID, aMaturity_lvl_list, aRelease="") -> list():
        """

        :param aFeature_ID:
        :param aMaturity_lvl_list:
        :param aRelease:
        :return:
        """
        features = self.iSynergy_command.query_features_major(aFeature_ID, aMaturity_lvl_list, aRelease)
        # DB#NO || TYPE || STATUS || VARIANT || SYNOPSIS || SPECIFICATION || PLANNED_REL || IN_REL

        feature_list = []
        for feature_txt in features.splitlines():
            temp_cr = synergy_change()
            feature_info = feature_txt.split(" || ")
            cr_name_list = feature_info[0].split("#")
            temp_cr.set_db(cr_name_list[0])
            temp_cr.set_number(cr_name_list[1])
            temp_cr.set_request_type(feature_info[1])
            temp_cr.set_status(feature_info[2])
            temp_cr.set_ft_variant(feature_info[3])
            temp_cr.set_head(feature_info[4])
            temp_cr.set_ft_specification(feature_info[5])
            temp_cr.set_ft_planned_for_release(feature_info[6])
            temp_cr.set_ft_test_int_build_vers(feature_info[7])
            print(temp_cr)
            feature_list.append(temp_cr)

        return feature_list

    def get_cr_by_free_string_c(self, aFreeStringC, aPlatform=None):

        cr_by_free_string_c = self.iSynergy_command.query_cr_by_free_string_c(aFreeStringC, aPlatform)
        # DB#NO || owner || change_request_status || severity || platform_module_name || problem_synopsis || change_type || free_string_b

        temp_cr_list = []

        for cr_info in cr_by_free_string_c.splitlines():
            temp_cr = synergy_change()
            cr_info_list = [info.strip() for info in cr_info.split(" || ")]

            cr_name_list = cr_info_list[0].split("#")
            temp_cr.set_db(cr_name_list[0])
            temp_cr.set_number(cr_name_list[1])
            temp_cr.set_status(cr_info_list[2])
            temp_cr.set_severity(cr_info_list[3])
            temp_cr.set_module(cr_info_list[4])
            temp_cr.set_head(cr_info_list[5])
            temp_cr.set_request_type(cr_info_list[6])
            temp_cr.set_ftr_from_text(cr_info_list[7])
            temp_cr.set_free_string_c(aFreeStringC)
            temp_cr_list.append(temp_cr)

        return temp_cr_list

    def get_pr_created(self, aInit_date_str, aFinal_date_str):
        """
        gets list of PRs created from  aInit_date_str to aFinal_date_str
        """
#%change_request || %change_request_status || %platform_module_name || %severity || %free_string_c || %free_string_b || %problem_synopsis || %test_date || %solved_date || %implement_date || %owner || %analysis_responsible || %resolver || %test_responsible
        out_created_pr = self.iSynergy_command.query_pr_created_in_date_scope(aInit_date_str, aFinal_date_str)
        out_created_pr_lines = out_created_pr.splitlines()

        temp_pr_list = []

        for created_pr in out_created_pr_lines:
            # remove unnecessary spaces
            created_pr = re.sub("\s+", " ", created_pr)
            pr_info = created_pr.split('||')

            # decide if PR is related to current baseline
            temp_pr = synergy_change()
            cr_name = re.sub(" ", "", pr_info[0])
            cr_name_list = cr_name.split("#")
            temp_ftrs = synergy_ftr()
            temp_ftrs.set_bl(re.sub(" ", "", pr_info[4]))
            temp_ftrs.set_cr(cr_name_list[1])
            temp_ftrs.set_db(cr_name_list[0])
            temp_ftrs.set_name(re.sub(" ", "", pr_info[5]))

            temp_pr.set_db(cr_name_list[0])
            temp_pr.set_number(cr_name_list[1])
            temp_pr.set_status(re.sub(" ", "", pr_info[1]))
            temp_pr.set_severity(re.sub(" ", "", pr_info[3]))
            temp_pr.add_ftr(temp_ftrs)

            temp_pr.set_head(pr_info[6])
            temp_pr.set_test_date(re.sub(" ", "", pr_info[7]))
            temp_pr.set_solved_date(re.sub(" ", "", pr_info[8]))
            temp_pr.set_analysis_date(re.sub(" ", "", pr_info[9]))
            temp_pr.set_owner(re.sub(" ", "", pr_info[10]))
            temp_pr.set_analysis_resp(re.sub(" ", "", pr_info[11]))
            temp_pr.set_implement_resp(re.sub(" ", "", pr_info[12]))
            temp_pr.set_test_resp(re.sub(" ", "", pr_info[13]))
            temp_pr_list.append(temp_pr)

        return temp_pr_list

    def get_any_remaining_customer(self, platform_name):
        """
            Return a list of all the open CR/PR for a list of PDs
        :return:
        """
        return_value = []   # A list of cr/pr to be returned
        command = self.iSynergy_command
        modifiable_in = self.iSynergy_command.iDb_id
        open_problem = command.query_any_remaining_open_customer(platform_name, modifiable_in, self.closed_state, self.internal_db)

        for remaining in open_problem.splitlines():
            temp_cr = synergy_change()
            pr_info_list = remaining.split(" || ")

            cr_name_list = pr_info_list[0].split("#")
            temp_cr.set_db(cr_name_list[0])
            temp_cr.set_number(cr_name_list[1])
            temp_cr.set_status(pr_info_list[1])
            temp_cr.set_severity(pr_info_list[2])
            temp_cr.set_module(pr_info_list[3])
            temp_cr.set_head(pr_info_list[4])

            return_value.append(temp_cr)

        return return_value

    def get_earlier_related(self, change_request):
        """

        :param cr:   a synergy_change
        :return:
        """
        earlier_related = []
        command = self.iSynergy_command
        buildspec = change_request.get_object_spec()
        if buildspec == '<void>' or not buildspec:
            buildspec = command.query_cr_objectname(change_request.get_display())
        buildspec = sanitize.sanitizeString(buildspec)

        if buildspec:
            out_cr_info = command.query_cr_earlier_related(buildspec)

            for parent in out_cr_info.splitlines():
                pr_info_list = parent.split(" || ")
                cr_name_list = pr_info_list[0].split("#")

                temp_cr = synergy_change()
                temp_cr.set_db(cr_name_list[0])
                temp_cr.set_number(cr_name_list[1])
                temp_cr.set_status(pr_info_list[1])
                temp_cr.set_severity(pr_info_list[2])
                temp_cr.set_module(pr_info_list[3])
                temp_cr.set_head(pr_info_list[4])
                temp_cr.add_later_related(change_request)

                # Add dependency to the parent
                change_request.add_earlier_related(temp_cr)
                earlier_related.append(temp_cr)

        return earlier_related

    def get_later_related(self, change_request):
        """

        :param cr:   a synergy_change
        :return:
        """
        later_related = []
        command = self.iSynergy_command
        buildspec = change_request.get_object_spec()
        if buildspec == '<void>' or not buildspec:
            buildspec = command.query_cr_objectname(change_request.get_display())
        buildspec = sanitize.sanitizeString(buildspec)

        if buildspec:
            out_cr_info = command.query_cr_later_related(buildspec)

            for parent in out_cr_info.splitlines():
                pr_info_list = parent.split(" || ")
                cr_name_list = pr_info_list[0].split("#")

                temp_cr = synergy_change()
                temp_cr.set_db(cr_name_list[0])
                temp_cr.set_number(cr_name_list[1])
                temp_cr.set_status(pr_info_list[1])
                temp_cr.set_severity(pr_info_list[2])
                temp_cr.set_module(pr_info_list[3])
                temp_cr.set_head(pr_info_list[4])
                temp_cr.add_earlier_related(change_request)

                # Add dependency to the parent
                change_request.add_later_related(temp_cr)
                later_related.append(temp_cr)

        return later_related


    def get_pr_by_test_reference(self, test_reference_id):
        """
        :param self: cli_query_parser object
        :param tr_id (test_reference_id): string
        :return: synergy_task object(s) as a list
        """
        # Query expected structure
        # TP_Dpk# || STATUS || SEVERITY || SYNOPSIS

        query = self.iSynergy_command.query_test_reference(test_reference_id)
        temporary_pr_list = []

        for query_line in query.splitlines():
            temp_pr = synergy_change()
            query_info = query_line.split(" || ")
            pr_id = query_info[0].split("#")
            temp_pr.set_number(pr_id[1])
            temp_pr.set_status(query_info[1])
            temp_pr.set_severity(query_info[2])
            temp_pr.set_head(query_info[3])

            temporary_pr_list.append(temp_pr)

        return temporary_pr_list
