import os
# Set the environment
shared_drive = r'dpfs02p001\didt6639'  # Python implementation on windows has some limitations on the max lenght for the files

BUIDIR_LNX = "/u01/app/jenkins/builds"
DOCDIR_LNX = "/u01/app/jenkins/documents"
SCRDIR_LNX = "/u01/app/jenkins/scripts"
BUIDIR_WIN = r"\\{0}\TELEMATICS_PLATFORM\Jenkins\builds".format(shared_drive)
DOCDIR_WIN = r"\\{0}\TELEMATICS_PLATFORM\Jenkins\documents".format(shared_drive)
SCRDIR_WIN = r"\\{0}\TELEMATICS_PLATFORM\Jenkins\scripts".format(shared_drive)

if os.name == 'posix':
    print("Running on Unix/Linux")
    buidir = BUIDIR_LNX
    docdir = DOCDIR_LNX
    scrdir = SCRDIR_LNX
elif os.name == 'nt':
    print("Running on Windows")
    buidir = BUIDIR_WIN
    docdir = DOCDIR_WIN
    scrdir = SCRDIR_WIN
else:
    print("OS not supported")
    exit()

print()
print("SETTING ENVIRONMENT VARIABLES: ")
os.environ['BUIDIR'] = buidir
os.environ['DOCDIR'] = docdir
os.environ['SCRDIR'] = scrdir

environList = os.environ
customDirs = ["BUIDIR", "DOCDIR", "SCRDIR"]
filterList = {my_key: environList[my_key] for my_key in customDirs}

if os.name == 'posix':
    formatString = "EXPORT {0}={1}"
else:
    formatString = "SET {0}={1}"

for key, value in filterList.items():
    print("\t" + formatString.format(key, value))

# Encoding:
encoding = "cp1252" if os.name == 'nt' else "utf-8"
