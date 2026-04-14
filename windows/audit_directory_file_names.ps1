# *****************************************************************************
# *
# *  (c) 2021 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:  audit_directory_file_names.ps1
# *
# *   Description:  Gets the files from the specified directory
# *                 and verify that they do follow the Naming Convention.
# ******************************************************************************
[cmdletbinding()]
Param
(
    [Parameter(Mandatory=$true,  Position=0)] [String] $directory    # e.g. "D:\Sharepoint"
)
$ScriptDir = Split-Path -parent $MyInvocation.MyCommand.Path
Import-Module $ScriptDir\modules\utils.psm1

$global:csv_contents = @()
$global:wrong_contents = @()
$global:non_configuration_items = @()
$global:ext_files = @()

$sharepoint_base = "$($telematics_sharepoint)/Project%20Documents"

function Validate_Project_Prefix
{
	[CmdletBinding()]
    [OutputType([Boolean])]
    Param
    (
		[Parameter(Mandatory=$true,  Position=0)][String] $file_name
    )

	if ($file_name -match "_")
	{
		#File name has a prefix
		$file_name_prefix = $file_name.Split("_")
		if ($file_name_prefix[0] -eq "platform")
		{
			#In case prefix is platform_apps
			$prefix_file = $file_name_prefix[0]+"_"+$file_name_prefix[1]
		}
		else
		{
			$prefix_file = $file_name_prefix[0]
		}
	}
	else
	{
		#The whole name is considered as a prefix
		$prefix_file = $file_name
	}
	Write-Host "Prefix = $prefix_file"
	return ($global:ProjectPrefixes -contains $prefix_file)

}

function Validate_No_Whites
{
	[CmdletBinding()]
    [OutputType([Boolean])]
    Param
    (
		[Parameter(Mandatory=$true,  Position=0)][String] $file_name
    )

	return -not ($file_name -match " ")

}

function Query_Files
{
    [CmdletBinding()]
    [OutputType([int])]
    Param
    (
		[Parameter(Mandatory=$true,  Position=0)] $Files,
		[Parameter(Mandatory=$true, Position=1)] $base
    )

	foreach ($file_element in $Files)
	{
		$file_name = $file_element.Name
		$file_name_full = $file_element.FullName
		$file_name_low = $file_name.ToLower()
		$file_ext = $file_element.Extension.replace(".","")
		$ValidFile = $FALSE
		Write-Host "file_name = $($file_name)"
		Write-Host "file_ext = $($file_ext)"
		if ($global:AcceptFiles -contains $file_ext)
		{
			$ValidFile = $TRUE
			#Write-Output "$file_ext"
			foreach($ignored in $global:IgnoredFiles)
			{
				#Write-Output "$ignored VS $file_name_low"
				if (($file_name_low -match $ignored) -or ($file_name_low.Length -gt 64))
				{
					Write-Host "Ignoring ""$($file_name_full)"" as it is not a Configuration Item per $($ignored)"
					$ValidFile = $FALSE
					$global:non_configuration_items += $file_name
					break
				}
			}
		}
		else{
			Write-Host "$file_name has an invalid extension: ""$file_ext"""
		}
		if ($ValidFile -eq $TRUE)
		{
			$path = $file_element.FullName
			$sharepoint_path = $path.replace($base, $sharepoint_base)
			$sharepoint_path = $sharepoint_path.replace("\","/")
			Write-Host "path = $($path)"
			Write-Host "sharepoint_path = $($sharepoint_path)"
			#Validate if external file
			if ($global:ExternalFiles -match $file_name)
				{
					Write-Host "Ignoring external file ""$sharepoint_path"""
					$global:ext_files += $file_name
				}
			$reason = @()
			$data = @{
				Filename = "$sharepoint_path"
				Comment = ""
			}
			$row = New-Object PSObject -Property $data
			$global:csv_contents = [Array]$global:csv_contents + $row

			#Validate no white spaces in file name
			if ((Validate_No_Whites($file_name_low)) -eq $FALSE)
			{
				#File name contains white spaces
				Write-Host "Bad White Space in $($sharepoint_path)"
				$reason += "Bad white space"
				$ValidFile = $FALSE
			}

			#Validate file name has a valid prefix
			if ((Validate_Project_Prefix($file_name_low)) -eq $FALSE)
			{
				#Filename has an invalid prefix
				Write-Host "Bad Prefix in $($sharepoint_path)"
				$reason += "Bad Prefix"
				$ValidFile = $FALSE
			}

			if (-Not $ValidFile){
				$row.Comment = $reason -join ","
				$global:wrong_contents = [Array]$global:wrong_contents + $row
			}
		}
	}
}


function Query_Folders
{
    [CmdletBinding()]
    Param
    (
		[Parameter(Mandatory=$true,  Position=0)] $Folders
    )

	$AllDirs = @()
	foreach($dir in $Folders)
	{
		$dirname = ($dir.Name)
		$dirname_low = $dirname.ToLower()
		$fullname = ($dir.FullName)
		$ValidDir = $TRUE
		Write-Host "Processing $($dirname)..."
		foreach($ignored in $global:IgnoreFolders)
		{
			#Write-Output "$ignored VS $dir"
			if ($dirname_low -match $ignored)
			{
				Write-Host "Ignoring $($dirname)"
				$ValidDir = $FALSE
				break
			}

		}
		if ($ValidDir -eq $TRUE)
		{
			$adir = @{
				Name = $dirname
				FullName = $fullname
			}
			$AllDirs += $adir
			Write-Host "Checking subdirectories for $($dirname)"
			$subDirs = Get-Folders $fullname
			if ($subDirs -ne $null){
				Write-Host "$subDirs"
				$subdirectories = Query_Folders $subDirs
				$AllDirs += $subdirectories
			}
		}
	}
	return $AllDirs
}

function Get-Files
{
    Param
    (
		[Parameter(Mandatory=$true,  Position=0)][String] $workspace
    )

	return Get-ChildItem -path $workspace | Where {$_.PSIsContainer -eq $false}

}

function Get-Folders
{
    Param
    (
		[Parameter(Mandatory=$true,  Position=0)][String] $workspace
    )

	return Get-ChildItem -path $workspace | Where {$_.PSIsContainer -eq $true}
}


function Inspect_Dir
{
    [CmdletBinding()]
    [OutputType([int])]
    Param
    (
        [Parameter(Mandatory=$true,  Position=0)] [String] $workspace
    )

    Begin
    {

    }
    Process
    {
		Write-Output "Scanning $($workspace)..."
		$Folders = Get-Folders $workspace
		$Alldirs = @()
		$Alldirs = Query_Folders $Folders

		#Write-Output "Scanning Files..."
		$Number_of_Dirs = $Alldirs.Count
		Write-Output "Directories and subdirectories: $Number_of_Dirs"
		foreach($singleDir in $Alldirs)
		{
		    $elementname = $singleDir.Name
			$elementfullname = $singleDir.FullName
			if ($elementfullname -ne "")
			{
				Write-Output "Verifying $elementfullname"
				$myfiles = Get-Files $elementfullname
				if ($myfiles -ne $null){
					Query_Files $myfiles $workspace
				}
				else{
				    Write-Host "No files found under $($elementfullname)"
				}
			}
		}
	}
}


# Main Routine

Conti_header

$config_file = Join-Path -Path $PSScriptRoot -ChildPath ..\config\documents\doc_naming_rule.json

Write-Host "Getting configurations from $config_file"
$json_naming_rule = (Get-Content $config_file)  -Join " " | ConvertFrom-Json

[String[]] $global:IgnoreFolders = $json_naming_rule.dir_ignore
Write-Host "Ignoring folders with:"
$global:IgnoreFolders  | foreach { Write-Host "-$_"}

[String[]] $global:AcceptFiles = $json_naming_rule.file_extension
Write-Host "Ignoring extensions different than:"
$global:AcceptFiles | foreach { Write-Host "-$_"}

[String[]] $global:IgnoredFiles = @("status", "presentation", "workaround", "submission_checklist", "jan", "feb", "marc", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec", "minutes", "meeting", "newsletter")
Write-Host "Ignoring files that contain the following texts in name: $global:IgnoredFiles"

[String[]] $global:ProjectPrefixes = $json_naming_rule.project_prefix
Write-Host "Verifying files contains one of these prefixes:"
$global:ProjectPrefixes | foreach { Write-Host "-$_"}

[String[]] $global:ExternalFiles = $json_naming_rule.external_files
Write-Host "External files to be ignored:"
$global:ExternalFiles | foreach { Write-Host "-$_"}


If(test-path $directory){
	Inspect_Dir $directory

	header2("Non Configuration Items")
	foreach($ignored in $global:non_configuration_items)
	{
		Write-Host $ignored
	}

	header2("External Entities")
	foreach($ignored in $global:ext_files)
	{
		Write-Host $ignored
	}

	header1("Saving generated files")
	$File_suffix = Get-Date -Format yyyyMMddHHmmss
	$csv_file_name = "$($telematics_docdir)\evidence\Files_Report_$File_suffix.csv"
	$findings_file_name = "$($telematics_docdir)\evidence\Findings_Report_$File_suffix.csv"
	$global:csv_contents | Sort-Object -property Filename | Select-Object -property Filename | Export-Csv $csv_file_name -notype -encoding UTF8
	Write-Host "`nFiles Report saved to: $csv_file_name"
	$global:wrong_contents | Sort-Object -property Filename | select-object -property Filename,Comment,"Author","Author eMail","Editor","Editor eMail" |  Export-Csv $findings_file_name -notype -encoding UTF8
	Write-Host "Findings saved to: $findings_file_name"
} else {
    Write-Error "$($directory) does not exist, aborting!"
}