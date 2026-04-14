#!/usr/bin/python
# ***********************************************************************************************
# *
# *   (c) 2013-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:     synergy/structures.py
# *
# *   Description:  This python file provides the classes needed to hold synergy information
# *
# *   Revision History:
# *
# *   CQ#    Author           Date          Description of Change(s)
# *   -----  -------------    ----------    ------------------------------------------
# *          A. Gutierrez     05/30/2014    init version. imported from query.py
# *          A. Gutierrez     06/10/2014    expanded synergy_change to hold status&severity
# *          A. Gutierrez     07/11/2014    added support for monthly PR effort metrics
# *          A. Gutierrez     08/12/2014    added ID element to synergy_object
# *          A. Gutierrez     09/03/2014    update to include component changed in merger tracker
# *          A. Gutierrez     09/03/2014    update for the move form generator
# *          A. Gutierrez     10/03/2014    adding request type parameter
# *          Antonio Q.       11/21/2014    adding _str_ member for objects
# *          A. Gutierrez     11/27/2014    modified initialization for synergy_ftr
# *          A. Gutierrez     12/09/2014    fixing initialization issue fr ftrs
# *          A. Gutierrez     01/08/2015    cleaning code
# *          A. Quintero      02/24/2015    Adding object_spec property to Synergy_Change
# *          A. Quintero      02/24/2015    Adding iChange property to Synergy_Object
# *          A. Quintero      02/24/2015    Adding get_display method to changes and tasks
# *          A. Quintero      02/25/2015    Removing extra constructor for synergy_objects
# *          A. Quintero      02/26/2015    Adding get_type method to synergy_object
# *          A. Quintero      03/03/2015    Adding create_time attribute in synergy_object
# *          A. Quintero      03/05/2015    Updates for objects prints
# *          A. Gutierrez     04/16/2015    Updates to work on TP_HIGH combined release notes
# *          A. Gutierrez     05/01/2015    adding owner to CR structure
# *          A. Quintero      06/15/2015    Adding Earlier and Later related to the synergy_change
# *          A. Quintero      09/11/2015    Fixes for TP_Dpk#2256 findings
# *          A. Quintero      09/15/2015    Fixes for TP_Dpk#2261 findings
# *  3424    A. Quintero      01/06/2015    Findings for TP_HIGH_v03.14.00
# *  3492    A. Quintero      01/07/2016    Display a re-trigger link
# ***********************************************************************************************


import re
import time
from datetime import datetime

from cmlib.util import sanitize
from cmlib.util.util import separator
from cmlib.util.sanitize import sanitizeString

SORT_ORDER = {
    'S-Showstopper': 4,
    'A-Severe': 3,
    'B-Medium': 2,
    'C-Minor': 1,
    'N/A (for CR)': 0,
    None: -1
}

class synergy_task:
    """synergy_task
    class for an object to handle synergy task information related to the cm documentation
    """

    def __init__(self, aCompareTaskOutput=None, split_pipes=False):
        """create a task object from the output of a baseline -compare -task query expected format is

               TP_Dpk#336 Vehicle_Micro/1.0 uidg1234 Tue Dec 09 10:16:36 2014 Integration task for VuC V00.10.06_MERGE15

        :param aCompareTaskOutput:
        :param split_pipes:
        :return:
        """

        if aCompareTaskOutput:
            aCompareTaskOutput = sanitizeString(aCompareTaskOutput)
            task_info = aCompareTaskOutput.split(" || ") if split_pipes else aCompareTaskOutput.split(" ")
        else:
            task_info = []

        # Defaults:
        self.iCr_List = []

        if not task_info:
            self.iDb = 'NA'
            self.iNumber = '0'
            self.iObject_spec = 'task0-0:task:NA'
            self.iHeader = 'Empty Task'
            self.iDate = 'Mon Feb 29 00:00:00'
            self.iRelease = '/'
            self.iAuthor = 'NA'
        elif len(task_info) == 3:
            # If len is equal to 2 then the output is from the ccm query -task command
            # e.g: 'TP_Dpk#490 task490-1:task:TP_Dpk'
            self.iDb = task_info[0].split("#")[0]
            self.iNumber = task_info[0].split("#")[1]
            self.iObject_spec = task_info[1]
            self.iHeader = task_info[2]
        elif len(task_info) >= 9:
            temp_parsed = task_info[0].split("#")
            self.iDb = temp_parsed[0]
            self.iNumber = temp_parsed[1]
            self.iRelease = task_info[1]
            self.iAuthor = task_info[2]
            self.iDate = ''.join(s + ' ' for s in task_info[3:7])
            self.iHeader = ''.join(s + ' ' for s in task_info[8:])
        else:
            print("Task string is in bad format, impossible to instantiate")

    def get_author(self):
        """
        returns the author of the task
        """
        return self.iAuthor

    def get_number(self):
        """
        returns the number of the task
        """
        return self.iNumber

    def get_db(self):
        """
        returns the DB of the task
        """
        return self.iDb

    def get_head(self):
        """
        returns the header or description of the task
        """
        return self.iHeader

    def get_cr(self):
        """
        returns the CR related to the task
        """
        return self.iCr_List

    def get_object_spec(self):
        """

        :return:
        """
        return self.iObject_spec

    def get_display(self):
        if self.iDb:
            return "{0}#{1}".format(self.iDb, self.iNumber)
        else:
            return "{0}".format(self.iNumber)

    def set_cr(self, change_request):
        """set the CR to which the task is related

        :type change_request: str or list
        :param change_request:
        :return:
        """
        if not isinstance(change_request, list):
            change_request = [change_request]

        for cr in change_request:
            if cr not in self.iCr_List:
                self.iCr_List.append(cr)

    def set_object_spec(self, aObject_spec):
        """
        Set something
        """
        self.iObject_spec = aObject_spec

    def print_task(self):
        """
        prints details for the task (fancy print)
        """

        if (self.iNumber != None):
            all_crs = " "
            for one_cr in self.iCr_List:
                all_crs += one_cr
            info_string = "\nNUMBER: {0}\nDB: {1}\nRELEASE: {2}\nAUTHOR: {3}\nDATE: {4}\nHEADER: {5}\nCR: {6}"
            print(info_string.format(self.iNumber, self.iDb, self.iRelease,
                                     self.iAuthor, self.iDate, self.iHeader,
                                     all_crs))

    def print_task_single(self):
        """prints details for the task

        :rtype : None
        :return:
        """

        if self.iNumber is not None:
            all_crs = ' '.join("{} ".format(one_cr) for one_cr in self.iCr_List)
            print("\t TASK: {0}#{1:12}\t{2}\t{3} {4} {5} {6}".format(self.iDb, self.iNumber, self.iDate, self.iRelease, self.iAuthor, self.iHeader, all_crs))

    def __str__(self):
        """
         default string with task information
         """

        if self.iObject_spec != "<void>":
            info = "TASK: {0}#{1}\tobject_spec:{2}".format(self.iDb, self.iNumber, self.iObject_spec)
        elif self.iNumber is not None:
            all_crs = " "
            for one_cr in self.iCr_List:
                all_crs += one_cr
            info = "{0} {1} {2} {3} {4} {5} {6}".format(self.iNumber, self.iDb,
                                                        self.iRelease,
                                                        self.iAuthor,
                                                        self.iDate, all_crs,
                                                        self.iHeader)
        else:
            info = " "

        return info


class synergy_ftr:
    """
    class for an object to handle synergy ftr information related to the cm documentation
    """

    def __init__(self, cr_free_string_abc_list=None):
        """
        create ftr from the output of a query
        expected format is: displayname || free_string_a || free_string_b || free_string_c
        """

        if (cr_free_string_abc_list != None):
            info_list = cr_free_string_abc_list.split(" || ")
            cr_info = re.sub(" ", "", info_list[0])
            cr_info_list = (cr_info).split("#")
            self.iDb = cr_info_list[0]
            self.iCr = cr_info_list[1]
            self.iName = info_list[2]
            self.iBaseline = info_list[3]
        else:
            self.iName = "<void>"
            self.iDb = "<void>"
            self.iCr = "<void>"
            self.iBaseline = "<void>"

    def print_ftr_single(self):
        """
        prints to output the details of the FTR
        """
        if self.iName is not None:
            print("\tFTR: {0}#{1:12}\t{2} {3}".format(self.iDb, self.iCr, self.iName, self.iBaseline))

    def get_cr(self):
        """
        returns the CR associated
        """
        return self.iCr

    def get_bl(self):
        """
        returns the baseline associated
        """
        return self.iBaseline

    def set_bl(self, aBaseline):
        """
        sets the baseline associated
        """
        self.iBaseline = aBaseline

    def set_cr(self, aCr):
        """
        sets the baseline associated
        """
        self.iCr = aCr

    def set_db(self, aDb):
        """
        sets the db associated
        """
        self.iDb = aDb

    def set_name(self, aName):
        """
        sets the name associated
        """
        self.iName = aName

    def get_name(self):
        '''

        :return:
        '''
        return self.iName

    def __str__(self):
        """
        prints to output the details of the FTR
        """
        if (self.iName != None):
            info = "{0}#{1} {2} {3}".format(self.iDb, self.iCr, self.iName, self.iBaseline)
        else:
            info = " "

        return info


class synergy_change:
    """class for an object to handle synergy changes information related to the cm documentation
    """

    def __init__(self, aCompareQueryChangeOutput="dummy"):
        """
        create change from the output of a baseline -compare -change query
        expected format is:
            ETP_Dpk#111 NADIF debug console for ETP
        """

        self.iDb = "<void>"
        self.iNumber = "<void>"
        self.iHeader = "<void>"
        self.iFtr = []
        self.iTask = []
        self.iAttachment = []
        self.iStatus = None
        self.iSeverity = None
        self.iModule = None
        self.iCreation_date = None
        self.iTest_date = None
        self.iSolved_date = None
        self.iAnalysis_date = None
        self.iImplement_date = None
        self.iFree_string_a = "<void>"
        self.iFree_string_c = "<void>"
        self.iType = None
        self.iObject_spec = "<void>"
        self.ft_variant = None
        self.ft_specification = None
        self.ft_planned_for_release = None
        self.ft_test_int_build_vers = None
        self.iOwner = None
        self.iAnalysis_resp = None
        self.iImplement_resp = None
        self.iTest_resp = None
        self.iTest_progress = '<void>'
        self.iImplement_actual_effort = '<void>'
        self.iPlatform_module_version = '<void>'
        self.iPlatform_module_name = ''

        self.iLater_related = []
        self.iEarlier_related = []

        if aCompareQueryChangeOutput != "dummy":
            change_info = aCompareQueryChangeOutput.split(" ")
            self.iDb, self.iNumber = change_info[0].split("#")
            self.iHeader = ''.join(word + ' ' for word in change_info[1:])

    def add_earlier_related(self, aCr):
        if aCr not in self.iEarlier_related:
            self.iEarlier_related.append(aCr)
        else:
            print('Skipp from iEarlier_related: {} '.format(aCr))

    def add_later_related(self, aCr):
        if aCr not in self.iLater_related:
            self.iLater_related.append(aCr)
        else:
            print('Skipp from iLater_related: {} '.format(aCr))

    def add_ftr(self, aFtr):
        """
        add FTR to list
        """
        self.iFtr.append(aFtr)

    def add_task(self, aTask):
        """
        adds a task to he CR only if its not already there
        """
        if (aTask not in self.iTask):
            self.iTask.append(aTask)

    def print_change_single(self):
        """
        prints to output the details of the CR
        """
        if self.iNumber is not None:
            all_ftrs = ''.join(one_ftr.get_name() + " " for one_ftr in self.iFtr)
            print("\t CR: {0}#{1:12}\t{2:10}\t{3}".format(self.iDb, self.iNumber, all_ftrs, self.iHeader))

    def get_db(self):
        """
        returns CR db id
        """
        return self.iDb

    def get_ftr(self):
        """
        returns the list of FTRs
        """
        return self.iFtr

    def get_ftr_str(self):
        '''

        :return:
        '''

        ftr_str = ' '.join([ftr.get_name() for ftr in self.iFtr])

        return ftr_str.strip()

    def get_attachment(self):
        return self.iAttachment

    def get_attachment_str(self):

        attachment_str = ' '.join(attachment for attachment in self.iAttachment)

        return attachment_str

    def get_number(self):
        """
        returns the CR number
        """
        return self.iNumber

    def get_display(self):
        if self.iDb != "<void>":
            return "{0}#{1}".format(self.iDb, self.iNumber)
        else:
            return "{0}".format(self.iNumber)

    def get_head(self):
        """
        returns the CR header string
        """
        return self.iHeader

    def get_task(self):
        """
        returns the list of tasks related (relation does not come from synergy query)
        """
        return self.iTask

    def get_status(self):
        """
        get the status of the CR
        """
        return self.iStatus

    def get_severity(self):
        """
        get the severity of the CR
        """
        return self.iSeverity

    def get_module(self):
        """
        get the module of the CR
        """
        return self.iModule

    def get_creation_date_struct(self):
        """get the creation struct_time

        :rtype : time.struct_time
        """
        date_format = '%a %b %d %H:%M:%S %Y'
        creation_date_str = sanitize.sanitizeString(self.iCreation_date)
        creation_date = time.strptime(creation_date_str, date_format)

        return creation_date

    def get_creation_date_str(self):
        """get the creation date string

        :return:
        """
        return self.iCreation_date

    def get_test_date(self):
        """
        get the test date
        """
        return self.iTest_date

    def get_solved_date(self):
        """
        get the solved date
        """
        return self.iSolved_date

    def get_analysis_date(self):
        """
        get the analysis date
        """
        return self.iAnalysis_date

    def get_free_string_a(self):
        """
        get free_string_a
        """
        return self.iFree_string_a

    def get_free_string_c(self):
        """
        get free_string_c
        """
        return self.iFree_string_c

    def get_request_type(self):
        """
        get type of request
        """
        return self.iType

    def get_object_spec(self):
        return self.iObject_spec

    def get_ft_variant(self):
        return self.ft_variant

    def get_ft_specification(self):
        return self.ft_specification

    def get_ft_planned_for_release(self):
        return self.ft_planned_for_release

    def get_ft_test_int_build_vers(self):
        return self.ft_test_int_build_vers

    def get_owner(self):
        return self.iOwner

    def get_analysis_resp(self):
        return self.iAnalysis_resp

    def get_implement_resp(self):
        return self.iImplement_resp

    def get_test_resp(self):
        return self.iTest_resp

    def get_implement_actual_effort(self):
        return self.iImplement_actual_effort

    def get_test_progress(self):
        return self.iTest_progress

    def get_platform_module_version(self):
        return self.iPlatform_module_version

    def get_platform_module_name(self):
        return self.iPlatform_module_name

    def get_earlier_related_srt(self, delimiter=' ,'):
        return delimiter.join(ear.get_display() for ear in self.iEarlier_related)

    def get_later_related_srt(self, delimiter=' ,'):
        later_related_str = ''
        for later in self.iLater_related:
            head = later.get_head()[0:50]
            display = later.get_display()
            status = later.get_status()
            later_str = "{0} : [{1}] {2}... {3}"
            later_related_str += later_str.format(display, status, head, delimiter)
        return later_related_str

    def set_owner(self, anOwner):
        self.iOwner = anOwner

    def set_analysis_resp(self, aResponsible):
        self.iAnalysis_resp = aResponsible

    def set_implement_resp(self, aResponsible):
        self.iImplement_resp = aResponsible

    def set_test_resp(self, aResponsible):
        self.iTest_resp = aResponsible

    def set_db(self, aDb):
        """
        set the CR db
        """
        self.iDb = aDb

    def set_number(self, aNumber):
        """
        set the CR number
        """
        self.iNumber = aNumber

    def set_ftr(self, aFtr):
        """
        replace the list of FTRs with a given list
        """
        self.iFtr = aFtr

    def set_attachment(self, aAttachment):
        """
        replace the list of FTRs with a given list
        """
        self.iAttachment = aAttachment

    def set_status(self, aStatus):
        """
        set the status of the CR
        """
        self.iStatus = aStatus

    def set_severity(self, aSeverity):
        """
        set the severity of the CR
        """
        self.iSeverity = sanitizeString(aSeverity)

    def set_module(self, aModule):
        """
        set the module of the CR
        """
        self.iModule = aModule

    def set_head(self, aHeader):
        """
        returns the CR header string
        """
        self.iHeader = aHeader

    def set_ftr_from_list(self, aFtrList):
        """
        replaces the list of FTRs with the list provided
        """
        temp_list = []
        for anFtr in aFtrList:
            possibleCR = anFtr.get_cr()
            if possibleCR != "<void>":
                if possibleCR == self.iNumber:
                    temp_list.append(anFtr)
            else:
                if possibleCR == self.iNumber:
                    temp_list.append(anFtr)

        self.iFtr = temp_list

    def set_ftr_from_text(self, aFtrText):
        '''replaces the list of FTRs with the list provided

        :param aFtrText:
        :return:
        '''

        temp_list = []
        for ftr in separator.split(aFtrText):
            possibleFTR = synergy_ftr()
            possibleFTR.set_name(ftr)
            temp_list.append(possibleFTR)

        self.iFtr = temp_list

    def set_task_from_list(self, aTaskList):
        """
        replaces the list of tasks with the list provided
        """

        temp_list = []
        for aTask in aTaskList:
            for possibleCR in aTask.get_cr():
                if possibleCR != "<void>":
                    if possibleCR == (self.iDb + "#" + self.iNumber):
                        temp_list.append(aTask)
                else:
                    if possibleCR == self.iNumber:
                        temp_list.append(aTask)

        self.iTask = temp_list

    def set_creation_date(self, aDate):
        self.iCreation_date = aDate

    def set_test_date(self, aDate):
        self.iTest_date = aDate

    def set_solved_date(self, aDate):
        self.iSolved_date = aDate

    def set_analysis_date(self, aDate):
        self.iAnalysis_date = aDate

    def set_implement_date(self, aDate):
        self.iImplement_date = aDate

    def set_free_string_a(self, aString):
        self.iFree_string_a = aString

    def set_free_string_c(self, aString):
        self.iFree_string_c = aString

    def set_request_type(self, aType):
        self.iType = aType

    def set_object_spec(self, aObject_spec):
        self.iObject_spec = aObject_spec

    def set_ft_variant(self, aft_variant):
        self.ft_variant = aft_variant

    def set_ft_specification(self, aft_specification):
        self.ft_specification = aft_specification

    def set_ft_planned_for_release(self, aft_planned_for_release):
        self.ft_planned_for_release = aft_planned_for_release

    def set_ft_test_int_build_vers(self, aft_test_int_build_vers):
        self.ft_test_int_build_vers = aft_test_int_build_vers

    def set_implement_actual_effort(self, implement_actual_effort):
        self.iImplement_actual_effort = implement_actual_effort

    def set_test_progress(self, test_progress):
        self.iTest_progress = test_progress

    def set_platform_module_version(self, platform_module_version):
        self.iPlatform_module_version = platform_module_version

    def set_platform_module_name(self, platform_module_name):
        self.iPlatform_module_name = platform_module_name

    def __lt__(self, other):
        return SORT_ORDER[self.get_severity()] < SORT_ORDER[other.get_severity()]

    def __le__(self, other):
        return SORT_ORDER[self.get_severity()] <= SORT_ORDER[other.get_severity()]


    def __eq__(self, other):
        return SORT_ORDER[self.get_severity()] == SORT_ORDER[other.get_severity()]


    def __ne__(self, other):
        return SORT_ORDER[self.get_severity()] != SORT_ORDER[other.get_severity()]

    def __gt__(self, other):
        return SORT_ORDER[self.get_severity()] > SORT_ORDER[other.get_severity()]

    def __ge__(self, other):
        return SORT_ORDER[self.get_severity()] >= SORT_ORDER[other.get_severity()]

    def __str__(self):
        return_value = "synergy_change: {0}#{1:5}\tstatus: {5}\tanalysis: {2}\timplement: {3}\tsolved: {4}\tsynopsis:{synopsis}"
        synopsis = self.ft_specification if self.ft_specification else self.iHeader
        return_value = return_value.format(self.iDb, self.iNumber, self.iAnalysis_date, self.iImplement_date,
                                           self.iSolved_date, self.iStatus, synopsis=synopsis)

        return return_value


class synergy_baseline:
    """
    class for an object to handle synergy baseline information related to the cm documentation
    """

    def __init__(self, aBaselineHistoryOutput):
        """
        Create the list of changes from the output of a baseline -compare -change query.
        The expected format for each baseline should be similar to:
           ETP_Dpk#BOLERO_PLATFORM_V00.05.00 wlxq01  Vehicle_Micro/1.0 Integration Testing published_baseline Fri Apr 11 14:11:57 2014
        """

        self.iCrList = []  #list of CR (synergy_change objects) for the current baseline
        #split query input in to a list
        info = []
        for bl_info in aBaselineHistoryOutput.split(" "):
            if (bl_info != ''):
                info.append(bl_info)

        # Parse list of information strings from the query output
        self.iDb = (info[0].split("#"))[0]
        self.iName = (info[0].split("#"))[1]
        self.iOwner = info[1]
        self.iRelease = info[2]
        self.iDate = " "
        for date_info in info[len(info) - 5:len(info) - 1]:
            self.iDate += date_info + " "

    def print_baseline_single(self):
        """
        prints baseline information
        """
        if self.iName is not None:
            print("\tBASELINE: {0}#{1:12}\t{2} {3} {4}".format(self.iDb, self.iName, self.iOwner, self.iRelease,
                                                               self.iDate))

    def get_name(self):
        """
        returns name of baseline
        """
        return self.iName

    def get_date(self):
        """
        returns baseline creation date
        """
        return self.iDate

    def set_cr_from_list(self, aCrList):
        """
        set(replace) a list of CRs to the baseline CR list ONLY IF the CRs has FTRs matching the baseline name
        """
        temp_list = []
        for aCr in aCrList:
            for aFtr in aCr.get_ftr():
                if self.iName in aFtr.get_bl():
                    temp_list.append(aCr)
                    print('Attaching to baseline {}'.format(self.iName), aCr)

        self.iCrList = temp_list

    def add_cr(self, aCr):
        """add a Cr to the baseline CR list NO MATTER IF the CRs has FTRs matching the baseline name
        but only if Cr is not already there
        """
        for each_cr in self.iCrList:
            if each_cr.get_number() == aCr.get_number():
                break
        else:
            self.iCrList.append(aCr)

    def add_cr_from_list(self, aCrList):
        """
        set(replace) a list of CRs to the baseline CR list ONLY IF the CRs has FTRs matching the baseline name
        """
        for aCr in aCrList:
            for aFtr in aCr.get_ftr():
                if (self.iName in aFtr.get_bl()):
                    print("look! " + self.iName + " " + aFtr.get_bl())
                    print("add " + aCr.get_number() + " in " + self.iName)
                    print(len(self.iCrList))
                    self.add_cr(aCr)
                    #cr_missing=True
                    #for each_cr in self.iCrList:
                    #	if (each_cr.get_number() == aCr.get_number()):
                    #		cr_missing= False
                    #if (cr_missing):
                    #self.iCrList.append(aCr)

    def get_cr(self):
        """
        returns list of CRs for the baseline
        """
        return self.iCrList

    def add_task(self, aTask):
        """
        add a task to the baseline if matches with a CR in he list
        """
        for task_cr in aTask.get_cr():
            i = 0
            while (i < len(self.iCrList)):
                if (self.iCrList[i].get_number() == task_cr):
                    self.iCrList[i].add_task(aTask)
                i += 1

    def __str__(self):
        """
        print string information for the baseline
        """
        info = "BASELINE: {0}#{1:30}\t{2} {3} {4}".format(self.iDb, self.iName, self.iOwner, self.iRelease, self.iDate)
        return info


class synergy_object:
    """class for an object on synergy

    """

    def __init__(self, *args):
        """
            :arg add DOCSTRING
        """

        if len(args) == 1:
            # nadif_ecall_msd.c-TP_Dpk#6.1.1.1.6.1.5:csrc:ETP_Dpk#1
            aObj_spec = args[0]
            obj_spec = sanitizeString(aObj_spec)
            obj_name, obj_type, obj_instance = obj_spec.split(':')

            self.iName = obj_name.split('-')[0]
            self.iVersion = obj_name.split('-')[-1]
            self.iType = obj_type
            self.iInstance = obj_instance
            self.iRelease = '<void>'
            self.iTask = '<void>'
            self.iOwner = '<void>'
            self.iRoot = '<void>'
            self.iSpec = obj_spec
        elif len(args) == 8:
            self.iRoot = args[0]
            self.iName = args[1]
            self.iVersion = args[2]
            self.iType = args[3]
            self.iInstance = args[4]
            self.iRelease = args[5]
            self.iTask = args[6]
            self.iOwner = args[7]
            self.iSpec = None
        else:
            raise BaseException("Impossible to parse input for synergy_object")

        self.iId = None
        self.iChange = None
        self.iCreate_time = None

    def print_object_info(self):
        """
        print object information in fancy format
        """
        return_string = "\t Rel: {0} Name: {1} Root: {2} Version: {3} Task: {4} Owner: {5}"
        return_string.format(self.iRelease, self.iName, self.iRoot, self.iVersion, self.iTask, self.iOwner)
        return return_string

    def get_name(self):
        """
        return object name
        """
        return self.iName

    def get_version(self):
        """
        return object version
        """
        return self.iVersion

    def get_task(self):
        """
        return object asociated tasks
        """
        return self.iTask

    def get_owner(self):
        """
        return object owner
        """
        return self.iOwner

    def get_release(self):
        """
        return object release
        """
        return self.iRelease

    def get_root(self):
        """
        return object root dir
        """
        return self.iRoot

    def get_id(self):
        """
        return object id
        """
        return self.iId

    def get_spec(self):
        """
        return object specification
        """
        return self.iSpec

    def get_change(self):
        """
        return object specification
        """
        return self.iChange

    def get_type(self):
        """
        return object specification
        """
        return self.iType

    def get_create_time(self):
        """
        return object specification
        """
        return self.iCreate_time

    def set_id(self, anId):
        """
        set object id
        """
        self.iId = anId

    def set_spec(self, aSpec):
        """
        set object specification
        """
        self.iSpec = aSpec

    def set_change(self, aChange):
        """
        set object specification
        """
        self.iChange = aChange

    def set_create_time(self, aCreate_time):
        """
        set Create_time
        """
        if type(aCreate_time) is datetime:
            self.iCreate_time = aCreate_time
        else:
            # aCreate_time e.g: 'Mon Jan 19 17:11:12 2015 '
            aCreate_time = sanitizeString(aCreate_time)
            day_name, s_month, day, time, year = aCreate_time.split(' ')
            hour, minute, second = time.split(':')
            month = datetime.strptime(s_month, '%b').month
            self.iCreate_time = datetime(int(year), int(month), int(day),
                                         hour=int(hour), minute=int(minute), second=int(second))

    def __str__(self):
        info = "Name:{0}\tRoot:{1} Version:{2}\tTask:{3}\tOwner:{4}\tRel:{5} \tCreated: {6}"
        return info.format(self.iName, self.iRoot, self.iVersion, self.iTask, self.iOwner, self.iRelease,
                           self.iCreate_time)
