# *****************************************************************************
# *
# *  (c) 2017 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:  sharepoint_status_accounting.ps1
# *
# *   Description:  Gets the files from Telematics Sharepoint,
# *                 identifies the Configuration Items and verify
# *                 that they do follow the Naming Convention,
# *                 and their last version includes comments.
# ******************************************************************************

[cmdletbinding()]
Param
(
)

$ScriptDir = Split-Path -parent $MyInvocation.MyCommand.Path
Import-Module $ScriptDir\modules\utils.psm1
Import-Module $ScriptDir\modules\sharepoint_utils.psm1
Import-Module $ScriptDir\modules\excel_utils.psm1

$global:csv_contents = @()
$global:csv_wrong_contents = @()
$global:non_configuration_items = @()
$global:ext_files = @()
$global:ci_files = @()
$global:ci_dirs = @()

$telematics_sharepoint = "https://cws3.conti.de"

<#
.Synopsis
    Inspects the TP Sharepoint to get the files that are enforced to follow the Naming conventions

.EXAMPLE
    powershell .\sharepoint_status_accounting.ps1
#>

function Get-CILocation
{
	Param
    (
		[Parameter(Mandatory=$true,  Position=0)] [String] $sharepointSite
    )

    Begin
	{
		$ci_list = @()
		$config_items_xl = "$($sharepointSite)/content/11000788/Project%20Documents/Project%20Management/Planning/TP_Configuration_Item_List.xlsx"
		$sharepoint_ci_dir = Get-UpperUrlDir $config_items_xl
		$spreadsheet_name = "C.I. list"
		$first_ci_row = 2
		$ci_col = 4	#D

		$xl = Open-Excel
		if ($xl -eq $null){
			Write-Error "Could not open Excel!"
			return $ci_list
		}
		$workbook = Get-Workbook $xl $config_items_xl
		if ($workbook -eq $null){
			Write-Error "$config_items_xl could not be read. Aborting!"
		}
		else{
			Write-Host "$config_items_xl opened!"
			$spreadsheet = Get-Spreadsheet $workbook $spreadsheet_name
			if ($spreadsheet -eq $null){
				Write-Error "Spreadsheet not found. Aborting!"
			}
			else{
				Write-Host "$spreadsheet_name found!"
				$last_ci_row = Get-SpreadsheetRowsCount $spreadsheet
				Write-Host "Rows in spreadsheet: $last_ci_row"
				For ($row = $first_ci_row; $row -le $last_ci_row; $row++ ){
					$sharepoint_doc = Get-Cell $spreadsheet $row $ci_col
					if ($sharepoint_doc -ne $null -and $sharepoint_doc.EntireRow.hidden -ne $true)
					{
						Write-Verbose "Item $row not hidden"
						$found = $false
						$ci_text = $sharepoint_doc.text
						Write-Verbose "Item text in row $($row): $ci_text"
						if ($ci_text.startsWith($sharepointSite)){
							if ($ci_list -notcontains $ci_text){
								$ci_list += $ci_text
								Write-Host "$ci_text appended to CI List."
							}
							$found = $true
						}
						else{
							$ci_hyperlinks = Get-CellHyperlinks $spreadsheet $row $ci_col
							$ci_found = ""
							$base_url = $sharepoint_ci_dir
							foreach ($link in $ci_hyperlinks){
								$myAddress = $link.Address
								Write-Verbose "Original address: $myAddress"
								while ($myAddress.startsWith("../")){
									$myAddress = $myAddress -replace '../',''
									$base_url = Get-UpperUrlDir $base_url
									Write-Verbose "Removed ../"
									Write-Verbose "address: $myAddress"
									Write-Verbose "url: $base_url"
								}
								if ($myAddress.startsWith($sharepointSite)){
									$ci_found = $myAddress
								}
								else{
									$ci_found = "$($base_url)/$($myAddress)"
								}
								Write-Verbose "ci found: $ci_found"
								if ($ci_list -notcontains $ci_found){
									$ci_list += $ci_found
									Write-Host "$ci_found added to CI list!"
								}
								$found = $true
							}
							if ($found -ne $true){
								#No hyperlinks found
								Write-Host """$ci_text"" not in Telematics Sharepoint."
							}
						}
					}
					else{
						Write-Host "Row $row hidden. Ignoring!"
					}
				}
				header1 "CIs found:"
				$ci_list | foreach { Write-Host $_ }
			}
		}
		Close-Excel $xl
		return $ci_list
	}
}

function Inspect_Dir
{
    [CmdletBinding()]
    [OutputType([int])]
    Param
    (
		[Parameter(Mandatory=$true,  Position=0)] [String] $sharepointSite
    )

    Begin
    {
        header1("Setting environment")
        # Load the sharepoint client library, we're assuming it was previously installed in the client machine
        [System.Reflection.Assembly]::LoadWithPartialName("Microsoft.SharePoint.Client")

        # Fixed to the TP SharePoint site, this could be parametrized in the 'Param' section
        [String] $documentLibrary = "Project Documents";                                              # List from the Document Libraries
        [String] $documentFolder = ""                                                                 # Folder to be inspected. If empty, will inspect
                                                                                                      # the whole site
        # Initialisation required for validations
        [Microsoft.SharePoint.Client.Web] $web                                                        # Web interface to used on the SP site
        [Microsoft.SharePoint.Client.List] $docs = $null                                              # Stores the SP Document Libraries
        [Microsoft.SharePoint.Client.File] $theFile = $null                                           # Holds the file to be checked-in
        [Microsoft.SharePoint.Client.ClientContext] $context = $null                                  # Context used to load the SP site
        [Microsoft.SharePoint.Client.ClientObjectCollection] $theFiles = $null                        # Holds the files to be checked
        [Microsoft.SharePoint.Client.ClientObjectCollection] $tmpCollection = $null                   # Temporal collection used to navigate through the site
    }
    Process
    {
        header1("Opening context")
        $sharepoint = "$($sharepointSite)/content/11000788"
        $context = New-Object Microsoft.SharePoint.Client.ClientContext($sharepoint)
        $web = $context.Web
		$site = $context.Site
		$docs = $web.Lists.GetByTitle($documentLibrary)
		$List = $docs.RootFolder.Folders
		
		$context.Load($web)
		$context.Load($site)
		$context.Load($docs)
		$context.Load($List)
		
		Write-Host "INFO: Opening context for `"$sharepointSite`""
        try
		{
			$context.ExecuteQuery()
			Write-Host "Connected !" -foregroundcolor black -backgroundcolor Green
			Write-Host "Web contains $($docs.ItemCount) items."
		}
		catch
		{
			Write-Host "Impossible to reach $sharepointSite : bad password ?" -foregroundcolor black -backgroundcolor Red
			return
		}

		$Root_Directories_Number = $List.Count
		Write-Verbose "Scanning $Root_Directories_Number root folders"

		header1("Getting all Directories...")
		$Alldirs = Query_Folders $context $List $documentFolder

		#Write-Output "Scanning Files..."
		$Number_of_Dirs = $AllDirs.Count
		Write-Host "Directories and subdirectories: $Number_of_Dirs"
		foreach($singleDir in $AllDirs)
		{
			$elementname = $singleDir.Name
			try
			{
				$path = $singleDir.ServerRelativeUrl
			}
			catch {
				$path = $elementname
			}
			header2("Analyzing files inside ""$path""")
			$file_elements = $singleDir.Files
			Load-Execute $context $file_elements
			Query_Files $context $file_elements
		}
	}
}

# Main Routine

Conti_header

$config_file = Join-Path -Path $PSScriptRoot -ChildPath ..\config\documents\doc_naming_rule.json
Write-Verbose "Getting configurations from $config_file"
$json_naming_rule = (Get-Content $config_file)  -Join " " | ConvertFrom-Json
[String[]] $global:IgnoreFolders = $json_naming_rule.dir_ignore
Write-Verbose "Ignoring folders with $global:IgnoreFolders"
[String[]] $global:AcceptFiles = $json_naming_rule.file_extension
Write-Verbose "Ignoring extensions different than: $global:AcceptFiles"
[String[]] $global:IgnoredFiles = @("status", "presentation", "workaround", "submission_checklist", "jan", "feb", "marc", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec", "minutes", "meeting", "newsletter")
Write-Verbose "Ignoring files that contain the following texts in name: $global:IgnoredFiles"
[String[]] $global:ProjectPrefixes = $json_naming_rule.project_prefix
Write-Verbose "Verifying files contains one of these prefixes: $global:ProjectPrefixes"
[String[]] $global:ExternalFiles = $json_naming_rule.external_files
Write-Verbose "External files to be ignored: $global:ExternalFiles"

header2("Getting Configuration Items List")
$cilist = Get-CILocation $telematics_sharepoint

foreach ($ci in $cilist){
	if ($ci -match "RootFolder="){
		$new_ci = $ci.split("?")[1].split("&")[0] -replace "^RootFolder=",""
		$new_ci = [System.Web.HttpUtility]::UrlDecode($new_ci)
		#$new_ci = "{0}{1}" -f $telematics_sharepoint,$new_ci
		if ($global:ci_dirs -notcontains $new_ci){
			$global:ci_dirs += $new_ci
		}
	}
	else{
		$ci_extension = $ci.split(".")[-1]
		$ci = [System.Web.HttpUtility]::UrlDecode($ci) -replace $telematics_sharepoint,''
		if ($AcceptFiles -contains $ci_extension.ToLower()){
			if ($global:ci_files -notcontains $ci){
				$global:ci_files += $ci
			}
		}
		else{
			if ($global:ci_dirs -notcontains $ci){
				$global:ci_dirs += $ci
			}
		}
	}
}
$global:ci_files | foreach { Write-Verbose $_ }
$global:ci_dirs | foreach { Write-Verbose $_ }


#Inspect sharepoint
Inspect_Dir $telematics_sharepoint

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
$File_suffix = Get-Date -Format MMddyyHHmmss

$csv_file_name = "$telematics_docdir\evidence\TP_Sharepoint_Files_Report_$File_suffix.csv"
$global:csv_contents | Sort-Object -property Filename | Select-Object -property Filename,Version,Status,Author_Id,Author_Email,Editor_Email,Comment | Export-Csv $csv_file_name -notype
Write-Host("Files Report saved to: $csv_file_name")

$csv_file_name_wrong = "$telematics_docdir\evidence\TP_Sharepoint_Audit_Report_$File_suffix_Report_$File_suffix.csv"
$global:csv_wrong_contents | Sort-Object -property Filename | Select-Object -property Filename,Version,Status,Author_Id,Author_Email,Editor_Email,Comment | Export-Csv $csv_file_name_wrong -notype
Write-Host("Findings Report saved to: $csv_file_name_wrong")