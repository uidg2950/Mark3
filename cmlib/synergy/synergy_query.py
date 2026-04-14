#!/usr/bin/python
# ******************************************************************************
# * 
# *   (c) 2013-2014 Continental Automotive Systems, Inc., all rights reserved
# * 
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from 
# *   Continental Automotive Systems, Inc. is strictly forbidden.                                  
# *   
# *   Filename:     tp_query.py
# * 
# *   Description:  This python file provides the classes needed ETP's queries at synergy and rational change
# *
# *   Revision History:
# * 
# *   CQ#    Author           Date          Description of Change(s)
# *   -----  -------------    ----------    ------------------------------------------
# *             A. Gutierrez     11/12/2014    Init version, created from etp_query.py
# *             A. Gutierrez     11/27/2014    added query_task_name_list and get_free_string_list
# *             A. Gutierrez     12/01/2014    updated query logic for query_solved_pr and query_remaining_open_pr
# *             A. Gutierrez     01/05/2015    imported from tp_query.py
# *             A. Gutierrez     01/07/2015    dummies run method. Will use the one provided by a session handler
# *             A. Gutierrez     01/08/2015    cleaning code
# *             A. Gutierrez     02/19/2015    updating query to identify release history
# *             A. Quintero      02/24/2015    Adding query query_solved_pr_by_user and query_task_by_cr
# *             A. Quintero      02/25/2015    Updating query_solved_pr_by_user to accept start and end dates
# *             A. Quintero      03/03/2015    Adding creation time to query_object_by_task
# *             A. Quintero      03/03/2015    Updating query_solved_pr_by_user to return test_date
# *             A. Quintero      03/05/2015    Format updates
# *             A. Gutierrez     03/20/2015    Updates to work on TP_HIGH release notes
# *             A. Gutierrez     04/16/2015    Updates to work on TP_HIGH combined release notes
# *             A. Quintero      05/04/2015    Adding quotes to query_obj_difference
# *             A. Gutierrez     05/29/2015    Adding PR created query
# *             A. Gutierrez     05/01/2015    adding prs created query
# *             A. Quintero      09/01/2015    Add query_obj_content
# *             A. Quintero      09/14/2015    Add query_cr_later_related
# *             A. Quintero      09/15/2015    Fixes for TP_Dpk#2261 findings
# *   2986      A. Quintero      12/29/2018    include changes without tasks related
# *   2993      A. Quintero      12/30/2015    Findings for TP_HIGH_v03.13.00
# *   3424      A. Quintero      01/06/2015    Findings for TP_HIGH_v03.14.00
# *   3492      A. Quintero      01/07/2016    Display a re-trigger link
# *             E. Bernal        23/08/2016    Add query by test reference attribute
# *   6694      E. Bernal        7/10/2016     Exclude PRs with solved status
# *   7773      E. Bernal        9/12/2016     Multiple TCid on same PR as test reference
# ******************************************************************************


class SynergyQuery:
    """
    class for an object to run synergy cli queryies
    """

    def run(self, aCommand):
        """
        run the query
        """
        pass

    def query_tasks(self, aBaseline_old, aBaseline_new):
        """
        run the baseline compare command looking for tasks only.
        It requires the baselines to exist in CM Synergy
        """

        query_tasks_cmd= "ccm baseline -compare -tasks {0} {1}".format(aBaseline_old, aBaseline_new)
        return self.run(query_tasks_cmd)

    def query_changes(self, aBaseline_old, aBaseline_new):
        """
        run the baseline compare command looking for changes only
        """

        query_changes_cmd= "ccm baseline -compare -change_requests {0} {1}".format(aBaseline_old, aBaseline_new)
        return self.run(query_changes_cmd)

    def query_objects(self, aBaseline_old, aBaseline_new):
        """
        run the baseline compare command looking for objects only    
        """

        query_changes_cmd= "ccm baseline -compare -objects {0} {1}".format(aBaseline_old, aBaseline_new)
        return self.run(query_changes_cmd)

    def query_history(self, aRelease, Sorted=False):
        """
        run query for the published baseline history
        """

        if (Sorted):
            published_history_cmd= "ccm baseline -l -u -release {0} -ns".format(aRelease)
        else:
            published_history_cmd= "ccm baseline -l -u -release {0}".format(aRelease)

        return self.run(published_history_cmd)

    def query_history_sorted(self, aRelease):
        """
        run query for the published baseline history
        """

        published_history_cmd= "ccm baseline -l -u -release {0} -ns -f \"%displayname\"".format(aRelease)
        return self.run(published_history_cmd)

    def query_task_number(self, aTaskNumber):
        """
        run query for a task number
        """

        task_cmd= "ccm query -task {0} -u -f \"%owner || %task_synopsis || %change_request\"".format(aTaskNumber)
        return self.run(task_cmd)

    def query_task_name_list(self, aTask_name_list):
        """
        run query for a list with tasks names
        """

        task_query = ""
        for task_name in aTask_name_list:
            task_query += "task('{0}') or ".format(task_name)
        task_query += "task('')"
        task_cmd = "ccm query \"{0}\" -u -f \"%displayname || %owner || %task_synopsis || %change_request\"".format(task_query)
        return self.run(task_cmd)

    def query_free_string_cr_list(self, aCr_name_list):
        """
        run query for free_string_* in the list of CRs provided
        """

        cr_query=""
        for cr_name in aCr_name_list:
            cr_query+= "cr('{0}') or ".format(cr_name)
        cr_query+= "cr('')"
        free_str_cmd= "ccm query \"{0}\" -u -f \"%displayname || %free_string_a || %free_string_b || %free_string_c\"".format(cr_query)
        return self.run(free_str_cmd)

    def query_cr_by_free_string_c(self, aFree_string_c, aPlatform_name=None):
        """

        :param aFree_string_c:
        :param aPlatform_name:
        :return:
        """

        platform = " and (platform_name='{0}')".format(aPlatform_name) if aPlatform_name else ""
        free_str_cmd = "ccm query \"(free_string_c match '*{string_c}*') {platform}\" -u".format(string_c=aFree_string_c, platform=platform)
        free_str_cmd += " -f \"%change_request || %owner || %change_request_status || %severity || %platform_module_name || %problem_synopsis || %request_type || %free_string_b\""
        return self.run(free_str_cmd)

    def query_task_by_cr(self, aChange_object_spec):
        task_cmd = "ccm query -type task \"is_associated_task_of('{0}')\" -u -f \"%displayname || %objectname || %task_synopsis\" ".format(aChange_object_spec)
        return self.run(task_cmd)

    def query_object_by_task(self, a_task_object_spec):
        object_cmd = "ccm query \"is_associated_object_of('{0}')\" -u ".format(a_task_object_spec)
        object_cmd += "-f \"%objectname || %project || %create_time\""
        return self.run(object_cmd)

    def query_task_use(self, aTask_name):
        """
        run query for the baselines a task was used for, it expects a synergy_task object 
        """

        task_cmd= "ccm finduse -task {0} -all_baselines".format(aTask_name)
        return self.run(task_cmd)

    def query_solved_pr(self, aPlatform, test_as_solved=False):
        """
        run query for all problems for a platform matching platform name
        """

        if test_as_solved:
            test_is_solved= " or (crstatus='test') "
        else:
            test_is_solved= " "

        solved_pr_cmd = "ccm query \"(platform_name match '{0}') and (request_type='Problem Report') and ((crstatus='solved'){1}or (crstatus='concluded'))\" -u".format(aPlatform, test_is_solved)
        solved_pr_cmd += " -f \"%change_request || %change_request_status || %platform_module_name || %severity || %free_string_c || %free_string_b || %problem_synopsis || %test_date || %solved_date || %implement_date\""
        return self.run(solved_pr_cmd)

    def query_solved_pr_by_user(self, user_id, date_time_start=None, date_time_end=None, test_as_solved=False):
        # Fixed to the first and last day of the month
        if date_time_start is None or date_time_end is None:
            date = ""
        else:
            date_time_start = "time('{0}')".format(date_time_start.strftime("%b %d, %Y"))
            date_time_end = "time('{0}')".format(date_time_end.strftime("%b %d, %Y"))
            date = "and (test_date >= {0} and test_date <= {1})".format(date_time_start, date_time_end)

        # Check for status
        test_is_solved = "or (crstatus='test') " if test_as_solved else ""
        query_status = "and ((crstatus='solved') {0} or (crstatus='concluded'))".format(test_is_solved)

        solved_pr_cmd = r'''ccm query "(resolver='{0}') {1} {2}"'''.format(user_id, query_status, date)
        solved_pr_cmd += r''' -u -f "%objectname || %change_request ||  %test_date || %problem_synopsis || %platform_module_name || %crstatus"'''
        return self.run(solved_pr_cmd)

    def query_solved_pr_per_module(self, aPlatform, aModule_list, test_as_solved=False):
        """
        run query for all problems for a platform matching platform and module names
        """

        if test_as_solved:
            test_is_solved = " or (crstatus='test') "
        else:
            test_is_solved = " "

        module_options = ""
        for index, module_name in enumerate(aModule_list):
            module_options += "(platform_module_name='{0}') or (platform_module_name='{1}')".format(module_name, module_name.upper())
            if index < (len(aModule_list)-1):
                module_options += " or "

        solved_pr_cmd= "ccm query \"(platform_name match '{0}') and ({1}) and (request_type='Problem Report') and ((crstatus='solved'){2}or (crstatus='concluded'))\" -u".format(aPlatform, module_options, test_is_solved)
        solved_pr_cmd+=" -f \"%change_request || %change_request_status || %platform_module_name || %severity || %free_string_c || %free_string_b || %problem_synopsis || %test_date || %solved_date || %implement_date\""
        return self.run(solved_pr_cmd)

    def query_open_pr(self, aPlatform, aDb, aModule_list, test_as_closed=True):
        """Run query for all platform's open problems.

        :param aPlatform: The name of the platform to query.
        :param aDb: Id of the DB where PRs are modifiable.
        :param aModule_list:
        :param test_as_closed:
        :return:
        """
        test_is_closed = " and (crstatus!='test')" if test_as_closed else " "

        if aModule_list:
            module_options = " and ("
            for index, module_name in enumerate(aModule_list):
                module_options += "(platform_module_name='{0}') or (platform_module_name='{1}')".format(module_name, module_name.upper())
                if index < (len(aModule_list)-1):
                    module_options += " or "
            module_options += ")"
        else:
            module_options = ""

        open_pr_cmd = r'''ccm query "(platform_name match '{platform}') and (modifiable_in='{db}') and (area='Code') and (request_type='Problem Report') and (crstatus!='solved') and (crstatus!='duplicate') and (crstatus!='rejected') and (crstatus!='concluded') and (ca_state!='I_71'){test}{module}"'''.format(platform=aPlatform, db=aDb, test=test_is_closed, module=module_options)
        open_pr_cmd += r''' -u -f "%change_request || %change_request_status || %severity || %platform_module_name || %problem_synopsis || %create_time || %for_sv_release_planned || %platform_module_version"'''
        return self.run(open_pr_cmd)

    def query_remaining_open_cr(self, aPlatform, aDb, test_as_closed=True):
        """
        Run query for all platform's open changes.
           param aPlatform The name of the platform to query.
           param aDb Id of the DB where PRs are modifiable.
        """

        if (test_as_closed):
            test_is_closed= "and (crstatus!='test')"
        else:
            test_is_closed= " "

        open_pr_cmd= "ccm query \"(platform_name match '{0}') and (modifiable_in='{1}') and (area='Code') and (request_type='Change Request') and (crstatus!='solved') and (crstatus!='duplicate') and (crstatus!='rejected') and (crstatus!='concluded'){2}\"".format(aPlatform, aDb, test_is_closed)
        open_pr_cmd+= " -u -f \"%change_request || %change_request_status || %severity || %platform_module_name || %problem_synopsis\""
        return self.run(open_pr_cmd)

    def query_any_remaining_open_customer(self, aPlatform, aDb, closed_state=None, internal_db=None):
        '''Run query for all platform open changes.

        :param aPlatform:
        :param aDb:
        :param closed_state:    A list of 'closed' state to query against
        :param internal_db:     Not a PD db
        :return:
        '''
        status = ' '
        customer = ' '

        # invalid states, this means all open
        if closed_state:
            invalid_status = map(lambda x: "(crstatus!='{}')".format(x), closed_state)
            invalid_status = " and ".join(status for status in invalid_status)
            status = 'and ' + invalid_status

        if internal_db:
            invalid_c = map(lambda x: "(created_in!='{}')".format(x), internal_db)
            invalid_c = " and ".join(customer for customer in invalid_c)
            customer = 'and ' + invalid_c

        open_pr_cmd = "ccm query \"(platform_name match '{platform}') and (" \
                      "modifiable_in='{modifiable}') {status} " \
                      "{customer}\""

        open_pr_cmd = open_pr_cmd.format(platform=aPlatform, modifiable=aDb, status=status, customer=customer)

        open_pr_cmd += " -u -f \"%change_request || %change_request_status " \
                       "|| %severity || %platform_module_name || %problem_synopsis\""

        return self.run(open_pr_cmd)

    def query_get_item_id(self, aFile_name):
        """
        returns the synergy file specification for a file name
        """

        get_item_id_cmd= "ccm query -name {0} -f \"%objectname || %task || %in_baseline\" -u -ns".format(aFile_name)
        return self.run(get_item_id_cmd)

    def query_get_item_history(self, aObject_spec):
        """
        returns the synergy history for an item
        """

        get_item_history_cmd = "ccm history \"{0}\" -f \"%objectname || %change_request\"".format(aObject_spec)
        return self.run(get_item_history_cmd)

    def query_get_dir_objects(self):
        """
        returns the synergy objects within the current directoydir
        """

        get_dir_objects= "ccm dir"
        return self.run(get_dir_objects)

    def query_object_id(self, aName, aOwner, aVersion, aState):
        """
        returns the object id of an object
        """

        get_query_object_id= "ccm query -u -n \"{0}\" -o \"{1}\" -v \"{2}\" -s \"{3}\" -f \"%objectname %task\"".format(aName, aOwner, aVersion, aState)
        return self.run(get_query_object_id)

    def query_find_use(self, aObjectid):
        """
        returns the uasge of an object id
        """

        get_query_object_id= "ccm finduse \"{0}\"".format(aObjectid)
        return self.run(get_query_object_id)

    def query_cr_info(self, cr_id, Extended=False):
        """Run query for a CR info. It returns the string in format:

        :param cr_id: The name of the CR DB#CRNUMBER
        :param Extended: extended information
        :return: a str containing the CR information in the below format

        submitter || analysis_responsible || request_type || crstatus ||
        free_string_a || free_string_b || free_string_c || problem_synopsis

        if Extended == true:

            %change_request || %platform_module_name || %severity ||
            %test_date || %solved_date || %implement_date ||
            implement_actual_effort || test_progress
        """

        query_output_format= "%submitter || %analysis_responsible || %request_type || %crstatus || %free_string_a || %free_string_b || %free_string_c || %problem_synopsis"
        if Extended:
            query_output_format += " || %change_request || %platform_module_name || %severity || %test_date || %solved_date || %implement_date || %implement_actual_effort || %test_progress"
        query_output_format = r'"{output}"'.format(output=query_output_format)

        query_cr_info_cmd = r'''ccm query "cr('{0}')" -u -f {1}'''.format(cr_id, query_output_format)
        return self.run(query_cr_info_cmd)

    def query_cr_earlier_related(self, buildspec):
        """
        Run query for a CR info. It returns the string in format:
           submitter || analysis_responsible || request_type || crstatus || free_string_a || free_string_b || free_string_c || problem_synopsis
           param aCr The name of the build spec of the CR
        """

        output_format = "%change_request || %change_request_status || %severity || %platform_module_name || %problem_synopsis"
        output_format = "\"{0}\"".format(output_format)

        query = "ccm query \"has_related_problem('{cr}')\" -u -f {output}"
        query = query.format(cr=buildspec, output=output_format)
        return self.run(query)

    def query_cr_later_related(self, buildspec):
        """
        Run query for a CR info. It returns the string in format:
           submitter || analysis_responsible || request_type || crstatus || free_string_a || free_string_b || free_string_c || problem_synopsis
           param aCr The name of the build spec of the CR
        """

        output_format = "%change_request || %change_request_status || %severity || %platform_module_name || %problem_synopsis"
        output_format = "\"{0}\"".format(output_format)

        query = "ccm query \"is_related_problem_of('{cr}')\" -u -f {output}"
        query = query.format(cr=buildspec, output=output_format)
        return self.run(query)

    def query_cr_attachment(self, buildspec):
        '''

        :param buildspec:
        :return:
        '''
        query = r'''ccm query "is_attachment_of('{cr}')" -u -f {output}'''
        output_format = r'''"%attachment_name"'''

        query = query.format(cr=buildspec, output=output_format)
        return self.run(query)

    def get_maturity_query(self, aMaturity_lvl_list):
        maturity_query = ""
        for index, maturity_lvl in enumerate(aMaturity_lvl_list):
            maturity_query += "(crstatus='{0}')".format(maturity_lvl)
            if index < (len(aMaturity_lvl_list)-1):
                maturity_query += " or "

        return maturity_query

    def query_features(self, aFeature_ID, aMaturity_lvl_list, aRelease=""):
        """
        Run query for all featre tickets matching feature ID and list of maturity lvl. It returns the string in format:
            displayname || request_type || crstatus || ft_III20variant || problem_synopsis || ft_II1specification || ft_III30planned_for_release || ft_IV41test_int_build_vers
        """

        maturity_query = self.get_maturity_query(aMaturity_lvl_list)

        if aRelease != "":
            query_feature_cmd = """ccm query "(request_type='Feature Ticket') and (ft_III20variant='{feature}') and ({maturity}) and (ft_III30planned_for_release='{release}')" -u""".format(feature=aFeature_ID, maturity=maturity_query, release=aRelease)
        else:
            query_feature_cmd = """ccm query "(request_type='Feature Ticket') and (ft_III20variant='{feature}') and ({maturity})" -u""".format(feature=aFeature_ID, maturity=maturity_query)

        query_feature_cmd += """ -f "%displayname || %request_type || %crstatus || %ft_III20variant || %problem_synopsis || %ft_II1specification || %ft_III30planned_for_release || %ft_IV41test_int_build_vers" """
        return self.run(query_feature_cmd)

    def query_features_major(self, aFeature_ID, aMaturity_lvl_list, aRelease=""):
        """
        Run query for all feature tickets matching feature ID, list of maturity lvl and release major (if release provided). It returns the string in format:
            displayname || request_type || crstatus || ft_III20variant || problem_synopsis || ft_II1specification || ft_III30planned_for_release || ft_IV41test_int_build_vers
        """

        maturity_query = self.get_maturity_query(aMaturity_lvl_list)

        if aRelease != "":
            #Calculate major release
            major = (aRelease.split("."))[0]
            query_feature_cmd = """ccm query "(request_type='Feature Ticket') and (ft_III20variant='{feature}') and ({maturity}) and (ft_III30planned_for_release match '{major}*')" -u""".format(feature=aFeature_ID, maturity=maturity_query, major=major)
        else:
            query_feature_cmd = """ccm query "(request_type='Feature Ticket') and (ft_III20variant='{feature}') and ({maturity})" -u""".format(feature=aFeature_ID, maturity=maturity_query)

        query_feature_cmd += """ -f "%displayname || %request_type || %crstatus || %ft_III20variant || %problem_synopsis || %ft_II1specification || %ft_III30planned_for_release || %ft_IV41test_int_build_vers" """
        return self.run(query_feature_cmd)

    def query_obj_difference(self, object_a, object_b):
        """
        run query for the difference between 2 objects
        """

        query_obj_difference_cmd = "ccm diff {0} {1}".format(object_a, object_b)
        return self.run(query_obj_difference_cmd)

    def query_obj_content(self, object_a):
        """
        run query for the difference between 2 objects
        """

        query_obj_difference_cmd = "ccm cat {0}".format(object_a)
        return self.run(query_obj_difference_cmd)

    def query_user_workload(self, aUid):
        """
        run query to get workload for an ID
        returns string "%change_request || %request_type || %change_request_status || %severity || %analysis_responsible || %crpr_supervisor || %owner || %problem_synopsis"
        """

        query_user_worload_cmd= "ccm query \"((analysis_responsible='{0}') or (crpr_supervisor='{0}')) and ((crstatus='implement') or (crstatus='analysis'))\"".format(aUid)
        query_user_worload_cmd+= " -f \"%change_request || %request_type || %change_request_status || %severity || %analysis_responsible || %crpr_supervisor || %owner || %problem_synopsis\" -u"
        return self.run(query_user_worload_cmd)

    def query_released_history(self, aRelease):
        """
        run query for the history of a release
        """

        query_released_history_cmd="ccm query \"(release='{0}') and (type='baseline')\" -s \"released\" -f \"%displayname\" -u -ns".format(aRelease)
        return self.run(query_released_history_cmd)

    def query_bl_release(self, aBaseline):
        """
        Return release for the indicated baseline
        """

        query_bl_release_cmd= "ccm query \"baseline('{0}')\" -u -f \"%release\"".format(aBaseline)
        query_out= self.run(query_bl_release_cmd)
        return query_out

    def query_pr_created_in_date_scope(self, aInitDateString=None, aFinalDateString=None):
        """
        Return PRs created between aInitDateString and aFinalDateString
        """

        date_time_start = aInitDateString.strftime("%b %d, %Y")
        date_time_end = aFinalDateString.strftime("%b %d, %Y")

        no_format_query = "ccm query \"(request_type='Problem Report') and (create_time >= time('{0}') and (create_time < time('{1}')))\""
        no_format_query = no_format_query.format(date_time_start, date_time_end)
        q_out_format = "\"%change_request || %change_request_status || %platform_module_name || %severity || %free_string_c || %free_string_b || %problem_synopsis || %test_date || %solved_date || %implement_date || %owner || %analysis_responsible || %resolver || %test_responsible\""
        cmd_query = "{0} -u -f {1}".format(no_format_query, q_out_format)
        query_out= self.run(cmd_query)
        return query_out

    def query_cr_objectname(self, aCr):
        query = "ccm query \"cr('{0}')\" -u -f \"%objectname\"".format(aCr)
        query_out = self.run(query)
        return query_out


    def query_test_reference(self, aTr_id):
        """
        Return query  matching by test reference (test case ID)
        :param aTr_id (Test_reference_ID): str
        :return: query string
        """

        no_format_query = "ccm query \"(cvtype='problem' and (crstatus!='solved' and crstatus!='rejected' and crstatus!='duplicate')) and (test_reference match '*{0}*')\"".format(aTr_id)
        q_out_format = "\"%change_request || %crstatus || %severity || %problem_synopsis\""
        cmd_query = "{0} -u -f {1}".format(no_format_query, q_out_format)
        query_out = self.run(cmd_query)
        return query_out
