# *****************************************************************************
# *
# *  (c) 2022 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:  audit_sharepoint_baseline.ps1
# *
# *   Description:  Reads the sharepoint file structure from a sharepoint baseline
# *                 and performs file names/directory names audits
# ******************************************************************************
[cmdletbinding()]
Param
(
    [Parameter(Mandatory=$true,  Position=0)] [String] $sharepoint_path    # e.g. C:\Users\uidp9671\Documents\Fermi_AP_4.5G\2022\TP_FERMI_AP_4_5_G_V00.01.12.55_CW14.1\TP_Sharepoint_TP_FERMI_AP_4_5_G_V00.01.12.55_CW14.xlsx
)

$ScriptDir = Split-Path -parent $MyInvocation.MyCommand.Path
Import-Module $ScriptDir\modules\utils.psm1
Import-Module $ScriptDir\modules\excel_utils.psm1

$global:ignored_paths = @()
$global:evaluated_paths = @()
$global:ignored_files = @()
$global:invalid_items = @()

$invalid_paths = @($sharepoint_basepath) #No files allowed at base path
$global:csv_contents = @()
$global:wrong_contents = @()
#$global:non_configuration_items = @()
$global:ext_files = @()

function create_data
{
	Param
	(
	    [Parameter(Mandatory=$true, Position=0)][String] $file_name
	)

	$data = @{
		Filename = "$($file_name_web)"
		Modified_By = ""
		Finding = ""
	}
	return $data
}

function create_row
{
	Param
	(
		[Parameter(Mandatory=$true, Position=0)][String] $file_name,
		[Parameter(Mandatory=$true, Position=1)][String] $finding
	)

	$data = create_data $file_name
	$data.Finding = $finding
	Write-Host($finding)
	$row = New-Object PSObject -Property $data
	return $row
}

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

function Validate_Files
{
    [CmdletBinding()]
    [OutputType([int])]
    Param
    (
		[Parameter(Mandatory=$true,  Position=0)] $file_name,
		[Parameter(Mandatory=$true, Position=1)] $item_path,
		[Parameter(Mandatory=$true, Position=2)] $modified_by
    )

	$file_name_full = "$($item_path)/$($file_name)"
	$file_name_web = "$($sharepoint_address)/$($file_name_full)"
	$file_name_low = $file_name.ToLower()
	$file_ext = $file_name.split(".")[-1]
	$ValidFile = $FALSE
	Write-Host("file_name = $($file_name)")
	Write-Host("file_ext = $($file_ext)")
	Write-Host("Web Address = $($file_name_web)")

	if ($invalid_paths.Contains($item_path))
	{
		$row = create_row $file_name_web "File in invalid path"
		$global:wrong_contents = [Array]$global:wrong_contents + $row
		$row.Modified_By = "$($modified_by)"
		$global:csv_contents = [Array]$global:csv_contents + $row
	}
	ElseIf ($global:AcceptFiles.Contains($file_ext))
	{
		$ValidFile = $TRUE
		#Write-Output "$file_ext"
		foreach($ignored in $global:IgnoredFiles)
		{
			#Escaping $ sign
			if ($ignored.Contains("$")) {
				$ignored = $ignored.replace("$","\$")
			}
			#Write-Host("$ignored VS $file_name_low")
			if ($file_name_low -match $ignored)
			{
				$ValidFile = $FALSE
				$reason = "Ignoring ""$($file_name_web)"" as it is not a Configuration Item per word $($ignored)"
				$row = create_row $file_name_web $reason
				$global:ignored_files += $row
				break
			}
		}
	}
	else{
		$reason = "$file_name has an invalid extension: ""$file_ext"""
		$row = create_row $file_name_web $reason
		$global:ignored_files += $row
	}
	if ($ValidFile -eq $TRUE)
	{
		Write-Host("Validate if external file...")
		foreach($extfile in $global:ExternalFiles)
		{
			if ($file_name -eq $extfile)
			{
				$ValidFile = $FALSE
				Write-Host "Ignoring external file ""$file_name_web"""
				$global:ext_files += $file_name_web
				break
			}
		}
	}
	if ($ValidFile -eq $TRUE)
	{
		$reason = @()
		$row = create_row $file_name_web " "
		$row.Modified_By = "$($modified_by)"
		$global:csv_contents = [Array]$global:csv_contents + $row

		#Validate no white spaces in file name
		if ((Validate_No_Whites($file_name_low)) -eq $FALSE)
		{
			#File name contains white spaces
			Write-Host "Bad White Space in $($file_name_web)"
			$reason += "Bad white space"
			$ValidFile = $FALSE
		}

		#Validate file name has a valid prefix
		if ((Validate_Project_Prefix($file_name_low)) -eq $FALSE)
		{
			#Filename has an invalid prefix
			Write-Host "Bad Prefix in $($file_name_web)"
			$reason += "Bad Prefix"
			$ValidFile = $FALSE
		}

		if (-Not $ValidFile){
			$row.Finding = $reason -join ","
			$global:wrong_contents = [Array]$global:wrong_contents + $row
		}
	}

}


function Validate_Folders
{
    [CmdletBinding()]
    Param
    (
		[Parameter(Mandatory=$true,  Position=0)] $dirname
    )

	$ValidDir = $TRUE
	#$dirname_low = $dirname.ToLower()
	Write-Host "Analizing path $($dirname)..."
	foreach($ignored in $global:IgnoreFolders)
	{
		#Write-Output "$ignored VS $dir"
		if ($dirname.ToLower() -match $ignored)
		{
			Write-Host "Ignoring $($dirname)"
			$ValidDir = $FALSE
			if (-Not $global:ignored_paths.Contains($dirname))
			{
			    $global:ignored_paths = [Array]$global:ignored_paths + $dirname
			}
			break
		}

	}
	$global:evaluated_paths = [Array]$global:evaluated_paths + $dirname
	if ($ValidDir -eq $TRUE)
	{
		Write-Host("$($dirname) to be analyzed")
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

[String[]] $global:IgnoredFiles = $json_naming_rule.file_ignore
Write-Host "Ignoring files that contain the following texts in name:"
$global:IgnoredFiles | foreach { Write-Host "-$_"}

[String[]] $global:ProjectPrefixes = $json_naming_rule.project_prefix
Write-Host "Verifying files contains one of these prefixes:"
$global:ProjectPrefixes | foreach { Write-Host "-$_"}

[String[]] $global:ExternalFiles = $json_naming_rule.external_files
Write-Host "External files to be ignored:"
#$global:ExternalFiles | foreach { Write-Host "-$_"}


If(test-path $sharepoint_path){
	header2("Openning $($sharepoint_path)")
	$excel = Open-Excel
	if ($excel -eq $null){
		Write-Error "Could not open Excel!"
		exit 1
	}
	Try {
		$workbook = Get-Workbook $excel $sharepoint_path

		if($workbook -eq $null)
		{
			Write-Error "Could not get $sharepoint_path"
			Close-Excel $excel
			exit 1
		}

		$last_sheet = Get-SpreadsheetCount $workbook

		for($sheet_number = 1; $sheet_number -le $last_sheet; $sheet_number++)
		{
			#Write-Host("Opening Spreadsheet")
			$spreadsheet = $workbook.Sheets.Item($sheet_number)
			$spreadsheet_name = $spreadsheet.name
			Write-Host("$($spreadsheet_name) opened!")

			header1("Processing elements!")

			$last_row = Get-SpreadsheetRowsCount $spreadsheet
			Write-Host("Scanning from line $($first_sharepoint_row) to $($last_row)")

			For ($row = $first_sharepoint_row; $row -le $last_row; $row++ ){
				$item_name = (Get-Cell $spreadsheet $row $item_name_column).text
				$item_type = (Get-Cell $spreadsheet $row $item_type_column).text
				$item_path = (Get-Cell $spreadsheet $row $item_path_column).text
				If($item_name.StartsWith("https:"))
				{
					#Need to sanitize text
					Write-Host("`n`nStriping item_name...")
					$item_name = $item_name.Substring($item_name.LastIndexOf("`n") + 1)
					Write-Host("New item_name: $($item_name)")
				}
				header2("Processing element $($row-1): $($item_name)")
				Write-Host("Type: $($item_type)")
				Write-Host("Path: $($item_path)")
				$relative_path = $item_path.replace("$($sharepoint_basepath)",".")
				#Write-Host("Relative Path: $($relative_path)")
				If($item_type -eq "Folder")
				{
					$path_to_verify = "$($relative_path)/$($item_name)"
					if($global:ignored_paths.Contains($relative_path))
					{
						$global:ignored_paths = [Array]$global:ignored_paths + $path_to_verify
						Write-Host("Ignoring $($path_to_verify) as is a subfoler of an ignored directory")
					} else {
						Validate_Folders $path_to_verify
					}
				}
				ElseIf($item_type -eq "Item")
				{
					If (-not $global:evaluated_paths.Contains($relative_path))
					{
						Write-Host("Path for $($item_name) not evaluated yet. Evaluating..")
						Validate_Folders $relative_path
					}
					if ($global:ignored_paths.Contains($relative_path))
					{
						Write-Host("Skipping $($item_name) as included in ignored directory")
					}
					else
					{
						$item_modified_by = (Get-Cell $spreadsheet $row $modified_by_column).text
						Validate_Files $item_name $item_path $item_modified_by
					}
				}
				else
				{
					if(-Not $global:invalid_items.Contains($item_type))
					{
						Write-Host("Warning! $($item_type) type is unexpected!")
						$global:invalid_items = [Array]$global:invalid_items + $item_type
					}
				}
			}#For row
		}#For Sheet
	}
	Catch {
		Write-Error "Problems processing $($sharepoint_path): $_"
		exit 1
	}
	Finally{
		Close-Excel $excel
	}

    header1("Results")

    header2("Ignored Directories:")
    $global:ignored_paths | foreach { Write-Host $_}

    header2("Non Configuration Items")
    $global:ignored_files | foreach { Write-Host $_.Filename $_.Finding }

    header2("External Entities")
    $global:ext_files | foreach { Write-Host $_ }

    header2("Analized Files")
    $global:csv_contents | Sort-Object -property Filename | select-object -property Filename | foreach { Write-Host $_.Filename}

    header1("Saving generated files")
    $File_suffix = Get-Date -Format yyyyMMddHHmms
    $evidence_path = "$($telematics_docdir)\evidence"
    if(!(test-path $evidence_path))
    {
        #write-host("Creating $($evidence_path)")
        New-Dir $telematics_docdir "evidence"
    }
    $csv_file_name = "$($evidence_path)\TP_Sharepoint_Files_Report_$File_suffix.csv"
    $findings_file_name = "$($evidence_path)\TP_Sharepoint_Findings_Report_$File_suffix.csv"
    $ignored_files_file_name = "$($evidence_path)\TP_Sharepoint_Non_Configuration_Items_Report_$File_suffix.csv"
    $external_files_file_name = "$($evidence_path)\TP_Sharepoint_External_Files_Report_$File_suffix.csv"

    Write-Host "`nGenerating Analized Files report..."
    $global:csv_contents | Sort-Object -property Filename | Select-Object -property Filename,Modified_By,Finding | Export-Csv $csv_file_name -notype -encoding UTF8
    Write-Host "Files Report saved to: $csv_file_name"

    Write-Host "`nGenerating Findings report..."
    $global:wrong_contents | Sort-Object -property Filename | select-object -property Filename,Modified_By,"Editor eMail",Finding,"Comment" |  Export-Csv $findings_file_name -notype -encoding UTF8
    Write-Host "Findings saved to: $findings_file_name"

    Write-Host "`nSaving Non Configuration Items report..."
    $global:ignored_files | Sort-Object -property Filename | select-object -property Filename,Finding | Export-Csv $ignored_files_file_name -notype -encoding UTF8
    Write-Host "Non Configuration Items Report saved to: $ignored_files_file_name"

    Write-Host "`nSaving External Files report..."
    $global:ext_files | ForEach { [PsCustomObject]@{Filename = $_}} | Export-Csv $external_files_file_name -notype -encoding UTF8
    Write-Host "External Files Report saved to: $external_files_file_name"
} else {
    Write-Error "$($sharepoint_path) does not exist, aborting!"
}