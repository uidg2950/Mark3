#!/usr/bin/python
# ******************************************************************************
# * 
# *   (c) 2013-2014 Continental Automotive Systems, Inc., all rights reserved
# * 
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from 
# *   Continental Automotive Systems, Inc. is strictly forbidden.                                  
# *   
# *   Filename:     nad_query.py
# * 
# *   Description:  This python file provides the classes needed Enad's queries at synergy and rational change
# *
# *   Revision History:
# * 
# *   CQ#    Author           Date          Description of Change(s)
# *   -----  -------------    ----------    ------------------------------------------
# *          A. Gutierrez     04/22/2015    Init version, created from enad_query.py
# ******************************************************************************

import shutil
import sys
import cmd
import os
import subprocess
import threading
from cmlib.synergy.synergy_query import *


########################################################################################################
#                                                                                                      #
#   SynergyQueryNADDpk                                                                                 #
#   class for an object to run synergy cli queryies for TP_Dpk                                         #
#                                                                                                      #
########################################################################################################
class SynergyQuery_NAD_Dpk(SynergyQuery):
    """
    class for an object to run synergy cli queryies
    """

    def __init__(self, aSessionHandler):
        self.iSessionHandler= aSessionHandler

    def run(self, aCommand):
        """
        run the command by the session handler
        """

        return self.iSessionHandler.handle_command(aCommand)