#!/usr/bin/python
# **-***************************************************************************
# *
# *   (c) 2014-2015 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:     file_names_report.py
# *
# *   Description:  This python script inspects naming validation for a directory
# *
# *   Revision History:
# *
# *   CQ#    Author           Date          Description of Change(s)
# *   -----  -------------    ----------    -----------------------------------
# *           A. Gutierrez    05/21/2015    init version
# *           Jose De La F.   05/20/2016    Report for Bad files include an 
# *                                         explanation.
# ******************************************************************************
import json
import os
import sys

def analyze_path(dir_path, extensions, prefixes, disciplines, domains, dir_ignore):
    bad_docs_dic={}
    std_docs=[]
    ignored_docs=[]
    print("Searching under " + dir_path)
    print("File extensions: " + ', '.join(extensions))
    print("Prefixes: " + ', '.join(prefixes))
    print("Disciplines: " + ', '.join(disciplines))
    print("Domains: " + ', '.join(domains))
    print("Directories to be ignored: " + ','.join(dir_ignore))

    print("\nStarting...")
	
    #walk through all files
    for root, dirs, subfiles in os.walk(dir_path):

        #examine files in valid directories
        for file in subfiles:
            doc_path=os.path.join(root,file)
            file_low= file.lower()
            doc_path_low= doc_path.lower()
            doc_dir_low_list= doc_path_low.split("\\")
            doc_dir_low_list.pop()
            doc_dir_low = "\\".join(doc_dir_low_list)

            #validate file directory
            #print("Check directory")
            valid_dir= True
            for a_dir in dir_ignore:
                #print("{0}VS{1}".format(a_dir,doc_dir_low))
                if a_dir in doc_dir_low:
                    valid_dir= False
                    break
            if not valid_dir:
                #print("IGNORED dir: {0}".format(doc_dir_low))
                ignored_docs.append(doc_path)
                break

            #print("Check extension")
            #validate file extension
            file_extn= (file_low.split(".")).pop()
            if file_extn not in extensions:
                #print("IGNORED extension: {0}".format(doc_path))
                ignored_docs.append(doc_path)
                break

            #validate no white spaces
            #print("Check blank")
            if " " in file:
                #print("BAD white space: {0}".format(doc_path))
                bad_docs_dic.update({doc_path : "Bad White space"})
                break

            #project prefix validation
            #print("Check prefix")
            if "_" in file:
                f_prefix= (file_low.split("_"))[0]
            else:
                f_prefix= file
            if f_prefix not in prefixes:
                #print("BAD prefix: {0}".format(doc_path))
                bad_docs_dic.update({doc_path : "Bad Prefix"})
                break

            #print("Check name")
            #Identify when document belongs to a release package
            if "_v" not in file_low:
                #validate discipline present
                discipline_present= False
                domain_correct= True
                for a_discipline in disciplines:
                    if a_discipline in file_low:
                        discipline_present= True
                        break
                if not discipline_present:
                    #print("BAD discipline: {0}".format(doc_path))
                    bad_docs_dic.update({doc_path : "Bad discipline"})
                    break
                else:
                    #validate correct domain if present
                    for a_domain in domains:
                        if (a_domain.lower() in file_low) and (a_domain not in file):
                            domain_correct= False
                            break
                if not domain_correct:
                    #print("BAD domain: {0}".format(doc_path))
                    bad_docs_dic.update({doc_path : "Bad domain"})
                    break

            #print("GOOD: {0}".format(doc_path))
            std_docs.append(doc_path)


    return [std_docs,bad_docs_dic,ignored_docs]

print("\n\n\
                       NHBBEHmHEBBEN\n\
                 NXPEBB B   B  B   EEBBBBk\n\
             NBBk XKB   BP EBkKB  BK 0   B EBK\n\
           BBK  EX   B   B  M 0E  B Nk BBB mP BMK\n\
        ,BM   BBMBB  HBBBBKmw mkEBBKBBBw BBX  BBPBB\n\
       B BPkBB 0  EBP       K          BBB  BB     BB\n\
     HB  B0  BMNBk    MNHBBBBBB           BBN wKBBBw B\n\
    BkNK  m  mB       BBBKBXkHBB            XB  B     B\n\
   Mk B   BkBk            kXkXBK              B0 BBBKN B\n\
   B   KBB P,          ,BBBkkPP                B B      B\n\
  mB       B    XBBB  BBKXkkkP                  B       B\n\
  Bm  0   XB KBBN  MBBBHkkkkkHBBBBBBBBBBBBBBBB  B   m   B\n\
  Bk  BB  MB X   BBkBBBBBBBBBBBBBPkkkkkBB  KBB  B   BM  B\n\
  wB       B   BBP         0kPmw BHEKEXB  BBB   B       B\n\
   B     mBMP  BX                BBP PBB  BBB  B KBBB  mB\n\
    B BBBK, BB                     BB  BBX    B Pm   B B\n\
    BB    BB  B                 mBB   BN    KP XX  PB B\n\
     XB,XB PNX BKB 0BBBBBBBBBBBBBBkBBBE, MKB B   BK ,B\n\
       BX    BB  ,XPH                 ,BK  B  BBHBmBB\n\
         BBkBm  BBM B PBXKBKPEKBBBBBBB  mBEHBB   Bm\n\
           XHK K  BB  k PB  B  B  B   B   P  0BBB\n\
              BBBHE  w, B  BBBPB  B   BBBXMBBk\n\
                  MBBBBBB  0,  B  HBBBHPE,\n\
                         mKELKEPKE, \n\n")
doc_path= sys.argv[1]

#read source format for namig convention
naming_jmap = ""
default_nm = "config/documents/doc_naming_rule.json"
nfmap = os.path.join(default_nm)
with open(nfmap) as json_src:
    naming_jmap = json.loads(json_src.read())

#parse naming convention
file_extension_list= naming_jmap["file_extension"]
project_prefix_list= naming_jmap["project_prefix"]
discipline_list= naming_jmap["discipline"]
domain_list= naming_jmap["domain"]
dir_ignore_list= naming_jmap["dir_ignore"]

#call analyser
file_list= analyze_path(doc_path, file_extension_list, project_prefix_list, discipline_list, domain_list, dir_ignore_list)

#report results
print("\n\n======== SUMMARY =========")
print("GOOD:        {0}".format(len(file_list[0])))
print("BAD:         {0}".format(len(file_list[1])))
print("IGNORED:     {0}".format(len(file_list[2])))
print("==========================\n.\n")


print("Good, summary:")
print("--------------")
for good_file in file_list[0]:
    print(good_file)
print("--------------")
print("\n")

print("Bad, summary:")
print("-------------")

if type(file_list[1]) == dict:
    bad_dic = file_list[1]
    for bad_file, bad_reason in bad_dic.items():
        try:
            print(bad_file + ", " + bad_reason)
        except Exception:
            print("==Error printing bad_file. Masking unsupported characters")
            print(bad_file.encode(sys.stdout.encoding, errors='replace'),bad_reason)
else:
    print("bad_dic is not a dictionary: %s",type(file_list[1]))
print("-------------")
print("\n")
