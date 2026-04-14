#!/usr/bin/python
# ******************************************************************************
# * 
# *   (c) 2013-2014 Continental Automotive Systems, Inc., all rights reserved
# * 
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from 
# *   Continental Automotive Systems, Inc. is strictly forbidden.                                  
# *   
# *   Filename:     query.py
# * 
# *   Description:  This python file provides the classes needed query synergy and rational change
# *
# *   Revision History:
# * 
# *   CQ#    Author           Date          Description of Change(s)
# *   -----  -------------    ----------    ------------------------------------------
# *          A. Gutierrez     12/05/2014    init Version. Imported from parse_build_options.py
# *
# ******************************************************************************



import shutil
import sys
import cmd
import os
import subprocess
import xml.etree.ElementTree as xml_parser


########### functions definition START ##############################################

def parse_xml_build_flags(file_name, baseline_prefix):
    build_flags=[]
    if "." in file_name:
        file_name_extension= ((file_name.split(".")).pop()).lower()
        if (file_name_extension == "xml"):
            xml_file_ok= True
            try:
                xml_tree= xml_parser.parse(file_name)
            except:
                xml_file_ok= False
                print("XML build set definition file error")

            if (xml_file_ok):
                xml_tree_root= xml_tree.getroot()
                baseline_tree= xml_tree_root.find("baseline_config")
                component_tree= xml_tree_root.find("build_component")

                #find all baseline build configurations to run
                components=[]
                if (baseline_tree != None):
                    baseline_components= baseline_tree.find(baseline_prefix)
                    components= baseline_components.findall("*")

                #find all build configurations to run
                for component in components:
                    build_sets_string=component.get("BUILD_CONFIG_SET")
                    build_sets= build_sets_string.split(",")
                    component= component_tree.find(component.tag)
                    if (component != None):
                        for build_set in build_sets:
                            build_set_options= component.find(build_set)
                            if (build_set_options != None):
                                build_flags.append([component.tag, build_set, build_set_options.text, build_set_options.items()])
                            else:
                                print("No build set '{0}' is present for the component '{1}' for '{2}'".format(build_set, component.tag,baseline_prefix))
                    else:
                        print("No component '{0}' found in the XML build set definition file for '{1}'".format(component.tag,baseline_prefix))
    return build_flags


def rewrite_configfile_bool_list(file_name, ordered_input_list, backup_file="build.config_backup"):
	#labels to identify the build configuration area
	config_area_start_label=	"::########### BUILD CONFIGURATION AREA ##################"
	config_area_end_label=		"::########### END BUILD CONFIGURATION AREA ##################"
	
	#read input file
	config_src = open(file_name)
	config_txt= config_src.read()
	config_src.close()
	
	#save a backup file
	shutil.move(file_name, backup_file)
	
	#create the new build options requested
	input_options=[]
	build_options=[]
	txt_lines=config_txt.splitlines()
	config_start=txt_lines.index(config_area_start_label)
	config_end=txt_lines.index(config_area_end_label)
	options_txt=txt_lines[config_start+2:config_end]
	i=0
	for input in ordered_input_list:
		low_input= input.lower()
		if (low_input == "yes" or low_input == "y" or low_input == "true"):
			input_options.append("=YES")
		else:
			input_options.append("=NO")
	
	for option in options_txt:
		if (("::" in option) or (option == "\n") or (option == "")):
			build_options.append(option)
		else:
			option_keys=option.split("=")
			if (i < len(input_options)):
				build_options.append(option_keys[0] + input_options[i])
				i=i+1
			else:
				build_options.append(option_keys[0] + "=NO")
	
	#replace the new options in the build.config file		
	txt_lines[config_start+2:config_end]= build_options
	
	#replace build.config		
	config_target = open(file_name, "w+")
	for output_line in txt_lines:
		config_target.write(output_line + "\n")
	config_target.close()
	
#	print(build_options)
	return build_options


def update_build_config(build_flags_list):
    new_build_config_options=""
    for build_flag in build_flags_list:
        new_build_config_options+= "{0}={1}\n".format(build_flag[0], build_flag[1])
    
    return new_build_config_options


########### functions definition ENDS##############################################

file_name= sys.argv[1]
baseline_prefix= sys.argv[2]


flags= parse_xml_build_flags(file_name, baseline_prefix)
for flag in flags:
    print("component: {0}".format(flag[0]))
    print("build_set: {0}".format(flag[1]))
    print("description: {0}".format(flag[2]))
    print(update_build_config(flag[3]))
