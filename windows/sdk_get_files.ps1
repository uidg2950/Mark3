# *****************************************************************************
# *
# *  (c) 2019-2020 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:  sdk_get_files.ps1
# *
# *   Description:  Gets the files intended for SDK releases from Telematics Sharepoint,
# *                 identifies the directory to scan (defined in separate .json).
# *                 A manifest of downloaded documents is generated.
# *                 Docs are compressed and uploaded to server storing
# *                 release documentation.
# *                 Based on sharepoint_get_files.ps1
# *   Requires:     Powershell 3.0 and the SharePoint client SPClient_x64.msi
# ******************************************************************************

[cmdletbinding()]
Param
(
    [Parameter(Mandatory=$true,  Position=0)] [String] $release,      # e.g. otp-sa515m-thick-sdk-constructor-3.y
    [Parameter(Mandatory=$true,  Position=1)] [String] $baseline,     # e.g. otp-sa515m-thick-3.1.2.3
    [Parameter(Mandatory=$true,  Position=2)] [String] $project,      # e.g. otp
    [Parameter(Mandatory=$true,  Position=3)] [String] $base_version, # e.g. thick-3.y
    [Parameter(Mandatory=$true,  Position=4)] [String] $cas_target_hw,# e.g. sa515m
    [Parameter(Mandatory=$false, Position=5)] [String] $internal = "false"
)

$ScriptDir = Split-Path -parent $MyInvocation.MyCommand.Path
Import-Module $ScriptDir\modules\utils.psm1
Import-Module $ScriptDir\modules\word_utils.psm1

Function Get-Indentation
{
    Param
	(    [Parameter(Mandatory=$true,  Position=0)] $type,
         [Parameter(Mandatory=$false, Position=1)] $level = 1 #inside a folder
	)
	    $indent_prefix =    " *"
        $directory_prefix = "+"
        $element_prefix =   "-"

        if ($type -eq "directory") {
            $prefix = $directory_prefix
        } else {
            $prefix = $element_prefix
        }
        $fillchars = "`t" * ($level + 1)
		return $indent_prefix + $fillchars + $prefix
}

Conti_header
header1("Details")
Write-Host("RELEASE:	$($release)")
Write-Host("BASELINE:	$($baseline)")
Write-Host("PROJECT:	$($project)")
Write-Host("BASE_VERSION:	$($base_version)")
Write-Host("CAS_TARGET_HW:	$($cas_target_hw)")
Write-Host("INTERNAL:	$($internal)")
divLine

$sw_release = "$($project)-$($cas_target_hw)-$($base_version)"
Write-Host("`nSW_RELEASE: $($sw_release)")

if ($internal.ToLower() -eq "true"){
    $pkg_suffix = "pkg_internal"
} else {
    $pkg_suffix = "pkg"
}

$sdk_pkg_docdir = "tp_sdk_$($sw_release)_$($pkg_suffix)"
$package_prefix = "tp_sdk_$($baseline)_$($pkg_suffix)"
$toolchain_pkg_docdir = "tp_toolchain_pkg"
$toolchain_pkg_prefix = "tp_toolchain_$($baseline)_pkg"
$filename_report = "manifest"
$filename_namingrules = "config\documents\sdk_documents.json"
$release_docdir = "$telematics_docdir\sdk_packages\$baseline"
$temporal_docdir = "$telematics_docdir\sdk_packages\Documents"
$rel_baseline_path = Join-Path -Path $telematics_reldir -ChildPath "$($sw_release)"
$rel_baseline_path = Join-Path -Path $rel_baseline_path -ChildPath "$($baseline)-devel"
$otp_baseline_path = Join-Path $telematics_docdir -ChildPath "$($sw_release)"
$otp_baseline_path = Join-Path $otp_baseline_path -ChildPath $baseline
$warningpreference = "Continue" #To indicate powershell to continue execution when warnings are found
$hash_algorithm = "MD5" #Format requested by customer

$package_contents = New-Object PSObject

# Main Routine

header1("Getting Configuration file")

# Set the rules to inspect the sharepoint (contained in a .json)
$config_file = Join-Path -Path $PSScriptRoot -ChildPath "$($filename_namingrules)"
If(!(test-path $config_file))
{
    Write-Host("Unable to find configuration file at: $config_file")
    return
}

Write-Verbose "Getting configurations from $config_file"
$json_sdk_docs = (Get-Content $config_file)  -Join " " | ConvertFrom-Json
[String[]] $IncludedDocuments = $json_sdk_docs.dir_include
Write-Verbose "Accept files from $($IncludedDocuments)"

header1("Creating local structure")

# Get the common url/path for remote and local resources
$localPath = Join-Path -Path $PSScriptRoot -ChildPath "$($sdk_pkg_docdir)"
If(test-path $localPath)
{
	Write-Host("Removing existing $($localPath)!")
	Try {
		Remove-Item -Force -Path $localPath -Recurse
	}
	Catch{
		Write-Error("$($localPath) cannot be removed!")
		exit 1
	}
}

Write-Host("Creating $($localPath)!")
New-Item -ItemType Directory -Force -Path $localPath

$doc_dirname = "Documents"
New-Dir $localPath $doc_dirname
$doc_dirpath = Join-Path -Path $localPath -ChildPath $doc_dirname
$package_contents | Add-Member NoteProperty "Documents" @()

$doxygen_dirname = "Doxygen"
New-Dir $localPath $doxygen_dirname
$doxygen_localpath = Join-Path -Path $localPath -ChildPath $doxygen_dirname
$package_contents | Add-Member NoteProperty "Doxygen" @()

$drivers_dirname = "Drivers"
New-Dir $localPath $drivers_dirname
$drivers_dirpath = Join-Path $localPath $drivers_dirname
$package_contents | Add-Member NoteProperty "Drivers" $null

$release_dirname = "release"
$release_dirpath = Join-Path $localPath $release_dirname
$package_contents | Add-Member NoteProperty "release" @()

$sdk_dirname = "sdk"
New-Dir $localPath $sdk_dirname
$sdk_dirpath = Join-Path $localPath $sdk_dirname
$package_contents | Add-Member NoteProperty "tarballs" @()

#For files at package root
$package_contents | Add-Member NoteProperty "others" @()

$localToolchainPath = Join-Path -Path $PSScriptRoot -ChildPath "$($toolchain_pkg_docdir)"
If(test-path $localToolchainPath)
{
	Write-Host("Removing existing $($localToolchainPath)!")
	Try {
		Remove-Item -Force -Path $localToolchainPath -Recurse
	}
	Catch{
		Write-Error("$($localToolchainPath) cannot be removed!")
		exit 1
	}
}

Write-Host("Creating $($localToolchainPath)!")
New-Item -ItemType Directory -Force -Path $localToolchainPath


header1("Downloading tarballs")

# Getting Constructor...
$sdk_constructor_filename = "sdk-constructor.tar.gz"
$sdk_constructor_path = Join-Path -Path $telematics_reldir -ChildPath $release | Join-Path -ChildPath $baseline |
                        Join-Path -ChildPath $sdk_constructor_filename
$sdk_constructor_localpath = Join-Path $sdk_dirpath $sdk_constructor_filename
Move-DirFile $sdk_constructor_path $sdk_constructor_localpath
$package_contents.tarballs += $sdk_constructor_filename

# Getting sdk...
$sdk_filename = "sdk.tar.gz"
$sdk_root = Join-Path -Path $rel_baseline_path -ChildPath "sdk"
$sdk_path = Join-Path -Path $sdk_root -ChildPath $sdk_filename
$sdk_localpath = Join-Path -Path $sdk_dirpath -ChildPath $sdk_filename
Move-DirFile $sdk_path $sdk_localpath
$package_contents.tarballs += $sdk_filename

header2("Downloading Doxygen")
$doxygen_filename = "$($baseline)_doxygen.tar.gz"
$doxygen_remotepath = Join-Path $otp_baseline_path -ChildPath $doxygen_filename
$doxygen_localfile = Join-Path $doxygen_localpath -ChildPath $doxygen_filename
Move-DirFile $doxygen_remotepath $doxygen_localfile
$package_contents.Doxygen += $doxygen_filename

header2("Downloading SDK-generated release contents")
$sdk_release_path = Join-Path -Path $telematics_reldir -ChildPath $release
$sdk_release_path = Join-Path -Path $sdk_release_path -ChildPath $baseline
$sdk_release_path = Join-Path -Path $sdk_release_path -ChildPath $release_dirname
Move-DirFile $sdk_release_path $localPath $true

$otp_versions_filename = "otp_versions.txt"
header2("Downloading $($otp_versions_filename)")
$otp_versions_remotepath = Join-Path $otp_baseline_path -ChildPath $otp_versions_filename
$docs_localpath = Join-Path $release_dirpath -ChildPath "docs"
If(!(test-path $docs_localpath)){
    write-host("Creating $($docs_localpath)")
    New-Dir $release_dirpath "docs"
}
$otp_versions_localfile = Join-Path $docs_localpath -ChildPath $otp_versions_filename
Move-DirFile $otp_versions_remotepath $otp_versions_localfile

$modem_qshrink_filename = "modem_qshrink.tar.gz"
header2("Downloading $($modem_qshrink_filename)")
$modem_qshrink_remotepath = Join-Path $rel_baseline_path -ChildPath $modem_qshrink_filename
$modem_qshrink_localfile = Join-Path $release_dirpath -ChildPath $modem_qshrink_filename
Move-DirFile $modem_qshrink_remotepath $modem_qshrink_localfile

$package_info_filename = "package-info.txt"
header2("Downloading $($package_info_filename)")
#To be downloaded from complete build until the one generated in sdk-constructor is fixed.
$package_info_remotepath = Join-Path $rel_baseline_path -ChildPath "release"
$package_info_remotepath = Join-Path $package_info_remotepath -ChildPath "docs"
$package_info_remotepath = Join-Path $package_info_remotepath -ChildPath $package_info_filename
$package_info_localfile = Join-Path $docs_localpath -ChildPath $package_info_filename
Move-DirFile $package_info_remotepath $package_info_localfile

#adding contents of release folder to bundle list
$release_contents = Get-ChildItem -path $release_dirpath -recurse -depth 2 -Name
foreach($element in $release_contents){
    $package_contents.release += $element
}

header2("Downloading otp-host")
$host_filename = "otp-host.tar.gz"
$host_path = Join-Path -Path $sdk_root -ChildPath $host_filename
$host_localpath = Join-Path -Path $localToolchainPath -ChildPath $host_filename
Move-DirFile $host_path $host_localpath

header2("Downloading toolchain")
$toolchain_filename = "toolchain.tar.gz"
$toolchain_path = Join-Path -Path $sdk_root -ChildPath $toolchain_filename
$toolchain_localpath = Join-Path -Path $localToolchainPath -ChildPath $toolchain_filename
Move-DirFile $toolchain_path $toolchain_localpath

header1("Getting documentation")
# Prepare the WebClient object needed to Download files
$WebClient = New-Object System.Net.WebClient
$WebClient.UseDefaultCredentials=$true

#$remote_DocRoot = "$($telematics_sharepoint)/Project Documents"
$remote_DocRoot = $temporal_docdir
$word_app = $null
$doc_suffix = Get-Date -format "yyyyMMdd"

Foreach($aDocument in $IncludedDocuments){
    $doc_filename = $aDocument.Split("/")[-1]
    $remote_document = "$($remote_DocRoot)/$($doc_filename)"
    $local_docpath = Join-Path -Path $doc_dirpath -ChildPath $doc_filename
    header2("Downloading $($remote_document)")
	Try{
	    $WebClient.DownloadFile( $remote_document, $local_docpath )
    } catch{
	    Write-Warning("$($remote_document) could not be downloaded!)")
	    Continue
	}
	$doc_extension = $doc_filename.Split(".")[-1]
	if ($doc_extension -eq "docx"){
	    $pdf_filename = [io.path]::GetFileNameWithoutExtension($local_docpath)
		$pdf_filename = "$($pdf_filename)-$($doc_suffix).pdf"
		$local_pdfpath = Join-Path -Path $doc_dirpath -ChildPath $pdf_filename
		Write-Host("Converting $($local_docpath) to $($local_pdfpath)!")
		If (!($word_app)){
			#word app not started
			Write-Host("Opening word app!")
			$word_app = open-word
			#Disable confirmation popup window before saving
			$word_app.Options.WarnBeforeSavingPrintingSendingMarkup = $false
		}
		Try{
		    doc2pdf $local_docpath $local_pdfpath $word_app
		    Write-Host("Deleting $($local_docpath)")
		    Remove-Item -path $local_docpath
		    $package_contents.Documents += $pdf_filename
		} catch {
		    Write-Warning("$($local_pdfpath) could not be created!")
		}
	} else{
	    $package_contents.Documents += $doc_filename
	}
}

#Reading line_versions.txt file
$line_versions_filename = "line_versions.txt"
$line_versions_path = Join-Path $otp_baseline_path -ChildPath $line_versions_filename
Write-Host("Reading $($line_versions_path)...")
try {
    $line_versions = Get-Content -Path $line_versions_path | Where-Object {$_ -match "REL_NAME="}
    $line_versions = $line_versions.Split("=")[-1]
} catch {
    Write-Warning("$($line_versions_path) could not be read!")
    $line_versions = ""
}
Write-Host("line_versions = $($line_versions)")
If($line_versions -ne ""){
    $release_notes_filename = "$($line_versions)_SDK_Release_Notes.docx"
    Write-Host("Downloading $($release_notes_filename)...")
    $release_notes_url = "$($remote_DocRoot)/Releases/Public/FERMI/$($line_versions)/$($release_notes_filename)"
    $local_rn_path = Join-Path $localPath -ChildPath $release_notes_filename
    $rn_downloaded = $false
    Try{
        $WebClient.DownloadFile( $release_notes_url, $local_rn_path )
        $rn_downloaded = $true
    } catch{
        Write-Warning("$($release_notes_url) could not be downloaded!)")
    }
    if($rn_downloaded){
        $rn_pdf_filename = [io.path]::GetFileNameWithoutExtension($local_rn_path)
        $rn_pdf_filename = "$($rn_pdf_filename)-$($doc_suffix).pdf"
        $local_rn_pdfpath = Join-Path -Path $localPath -ChildPath $rn_pdf_filename
        Write-Host("Converting $($local_rn_path) to $($local_rn_pdfpath)!")
        If (!($word_app)){
            #word app not started
            Write-Host("Opening word app!")
            $word_app = open-word
            #Disable confirmation popup window before saving
            $word_app.Options.WarnBeforeSavingPrintingSendingMarkup = $false
        }
        try{
            doc2pdf $local_rn_path $local_rn_pdfpath $word_app
            Write-Host("Deleting $($local_rn_path)")
            Remove-Item -path $local_rn_path
            $package_contents.others += $rn_pdf_filename
        } catch {
		    Write-Warning("$($local_rn_pdfpath) could not be created!")
        }
    }
}
try{
    #Closing word app
    close-word $word_app
} catch {
    Write-Warning("Problems found when closing word: $($_.Exception.Message)")
}

header1("Preparing Readme.txt!")
$readme_template_path = "$($ScriptDir)\documents\sdk_readme_template.txt"
$doc_year = Get-Date -format "yyyy"
$doc_internal_disclaimer = "This version is released for Continental usage only."

Write-Host("Reading template...")
try {
    $sdk_template = Get-Content -Path $readme_template_path -Raw
} catch {
    Write-Error("Template at $($readme_template_path) could not be read!")
	exit 1
}

Write-Host("Replacing year...")
$sdk_readme_text = ($sdk_template).Replace("TITLE.YEAR",$doc_year)
Write-Host("Setting Internal disclaimer...")
if ($internal.ToLower() -eq "true"){
    $internal_text = $doc_internal_disclaimer
} else{
    $internal_text = ""
}
$sdk_readme_text = ($sdk_readme_text).Replace("TITLE.INTERNAL",$internal_text)
Write-Host("Replacing baseline...")
$sdk_readme_text = ($sdk_readme_text).Replace("TITLE.BASELINE",$baseline)

header2("Filling Documents")
$readme_element_prefix = Get-Indentation "element"
$readme_directory_prefix = Get-Indentation "directory"

$documents_text = Get-ElementsText $package_contents.Documents $readme_element_prefix
$sdk_readme_text = ($sdk_readme_text).Replace("TITLE.DOCUMENTS",$documents_text)

header2("Filling Doxygen")
$doxygen_text = Get-ElementsText $package_contents.Doxygen $readme_element_prefix
$sdk_readme_text = ($sdk_readme_text).Replace("TITLE.DOXYGEN",$doxygen_text)

header2("Filling Release")
$release_text = ""
$release_dirs = "docs","images","metrics","devel","4K","2K"
[array]::sort($package_contents.release)
foreach($item in $package_contents.release){
    $item_text = $item.Split("\")[-1]
    if ($release_dirs.contains($item_text)){
        $prefix = $readme_directory_prefix
    } else {
        $prefix = $readme_element_prefix
    }
    if ($release_text -eq ""){
        $release_text = "$($prefix) $item"
    } else {
        $release_text += "`n$($prefix) $item"
    }
}
$sdk_readme_text = ($sdk_readme_text).Replace("TITLE.RELEASE",$release_text)

header2("Filling sdk")
$tarballs_text = Get-ElementsText $package_contents.tarballs $readme_element_prefix
$sdk_readme_text = ($sdk_readme_text).Replace("TITLE.TARBALLS",$tarballs_text)

$readme_filename = "Readme.txt"
$package_contents.others += $readme_filename

header2("Filling root files")
$others_text = ""
foreach($item in $package_contents.others){
    $item_text = $item.Split("\")[-1]
    $prefix = Get-Indentation "element" 0
    if ($others_text -eq ""){
        $others_text = "$($prefix) $item"
    } else {
        $others_text += "`n$($prefix) $item"
    }
}
$sdk_readme_text = ($sdk_readme_text).Replace("TITLE.OTHERS",$others_text)

header2("Saving $($readme_filename)")
$readme_path = Join-Path -path $localPath -ChildPath $readme_filename

$sdk_readme_text | Out-File $readme_path

# Compress and upload packages
header1("Uploading Packages to $($release_docdir)")

If (!(Test-Path $release_docdir)){
    Write-Host("$($release_docdir) does not exist. Creating it!")
    Try{
        New-Item -ItemType Directory -Force -Path $release_docdir
    }
	Catch{
        Write-Error("$($release_docdir) could not be created!")
        exit 1
    }
}

$filepath_package = Join-Path -Path $release_docdir -ChildPath $sdk_pkg_docdir

header2("Uploading $($filepath_package)")

If (Test-Path $filepath_package){
    Write-Host("$($filepath_package) already exists. Removing it!")
    Try{
        Remove-Item -Force -Path $filepath_package -Recurse
    }
    Catch{
        Write-Error("$($filepath_package) could not be removed!")
        exit 1
    }
}

try{
    Move-DirFile $localPath $filepath_package $true
}
catch {
    Write-Error("$($filepath_package) could not be uploaded!")
    exit 1
}
Write-Host("Package uploaded to: $filepath_package")

$errors = $false

header2("Preparing local toolchain package")
$toolchain_pkg_name = "$($toolchain_pkg_prefix).zip"
$localToolchainPkgPath = Join-Path $PSScriptRoot -ChildPath $toolchain_pkg_name
if (Test-Path "$($localToolchainPkgPath)"){
    Write-Host("Removing existing $($localToolchainPkgPath)!")
    Try {
        Remove-Item -Force -Path $localToolchainPkgPath
    }
    Catch{
        Write-Error("$($localToolchainPkgPath) cannot be removed!")
        exit 1
    }
}

Write-Host("Creating local package $($localToolchainPkgPath)")
Try{
    Add-Type -assembly "system.io.compression.filesystem"
    [io.compression.zipfile]::CreateFromDirectory("$localToolchainPath","$($localToolchainPkgPath)")
}
catch{
    Write-Error("$($localToolchainPkgPath) could not be created!")
    exit 1
}

Write-Host("Getting hash of generated toolchain package")
$localToolchainPkgPath_hash = Get-FileHashTP $localToolchainPkgPath $hash_algorithm | Select-object -property Hash
$localToolchainPkgPath_hash = $localToolchainPkgPath_hash.Hash
Write-Host($localToolchainPkgPath_hash)

$toolchain_pkg_hash_filename = "$($toolchain_pkg_prefix)_$($hash_algorithm).txt"
$toolchain_pkg_hash_path = Join-Path $PSScriptRoot -ChildPath $toolchain_pkg_hash_filename
Write-Host("Saving hash to $toolchain_pkg_hash_path")
Get-FileHashTP $localToolchainPkgPath -algorithm $hash_algorithm | Select-object -property Hash,Algorithm | Format-List | Out-File $toolchain_pkg_hash_path


$toolchain_filepath_zip = Join-Path -Path $release_docdir -ChildPath $toolchain_pkg_name
$toolchain_pkg_remote = Join-Path -Path $release_docdir -ChildPath $toolchain_pkg_hash_filename


Write-Host("Uploading $($toolchain_filepath_zip)")

try{
    Copy-Item -Path $localToolchainPkgPath -Destination $toolchain_filepath_zip
}
catch {
    Write-Error("$($toolchain_filepath_zip) could not be uploaded!")
    $errors = $true
}
Write-Host("External toolchain uploaded to: $toolchain_filepath_zip")

Write-Host("Uploading Toolchain Package hash")
try{
    Copy-Item -Path $toolchain_pkg_hash_path -Destination $toolchain_pkg_remote
}
catch {
    Write-Error("$($toolchain_pkg_remote) could not be uploaded!")
    $errors = $true
}
Write-Host("Package hash uploaded  to $($toolchain_pkg_remote)")

Write-Host("Getting hash of uploaded toolchain package")
$remoteToolchainPackage_hash = Get-FileHashTP $toolchain_filepath_zip -algorithm $hash_algorithm | Select-object -property Hash
$remoteToolchainPackage_hash = $remoteToolchainPackage_hash.Hash
Write-Host($remoteToolchainPackage_hash)


if ($localToolchainPkgPath_hash -ne $remoteToolchainPackage_hash){
    Write-Error("Hash values differ from $($localToolchainPkgPath) and $($toolchain_filepath_zip)!")
    $errors = $true
} else {
    Write-Host("Hash values match!")
}

header2("Cleaning area!")
$errors = Remove-DirFile $localPath $errors $true

$errors = Remove-DirFile $localToolchainPath $errors $true

$errors = Remove-DirFile $localToolchainPkgPath $errors

$errors = Remove-DirFile $toolchain_pkg_hash_path $errors

if ($errors){
    exit 1
}
