# *****************************************************************************
# *
# *  (c) 2018 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:  sharepoint_get_files.ps1
# *
# *   Description:  Gets the files from Telematics Sharepoint, identifies
# *                 the directories to scan (defined in separate .json)
# *                 and verify that they do follow the Naming Convention.
# *                 A manifest of downloaded documents is generated.
# *                 Docs are compressed and uploaded to server storing
# *                 release documentation.
# *   Requires:     Powershell 3.0 and the SharePoint client SPClient_x64.msi
# ******************************************************************************

[cmdletbinding()]
Param
(
    [Parameter(Mandatory=$true,  Position=0)] [String] $release,    # e.g. otp-1.y
    [Parameter(Mandatory=$true,  Position=1)] [String] $baseline    # e.g. otp-1.26.2.0
)

$ScriptDir = Split-Path -parent $MyInvocation.MyCommand.Path
Import-Module $ScriptDir\modules\utils.psm1
Import-Module $ScriptDir\modules\sharepoint_utils.psm1

$global:csv_contents = @()
$global:csv_wrong_contents = @()
$filename_docdir = "tp_external_doc"
$filename_report = "manifest"
$filename_namingrules = "config\documents\doc_naming_rules.json"
$release_docdir = "$telematics_docdir\$release\$baseline"
[Microsoft.SharePoint.Client.ClientContext] $context = $null

function Inspect_Dir
{
    # Uncomment next line to enable Write-Verbose outputs
    #[CmdletBinding()]
    [OutputType([int])]
    Param
    (
    )

    Begin
    {
        header1("Setting environment")
        # Load the sharepoint client library, we're assuming it was previously installed in the client machine
        [System.Reflection.Assembly]::LoadWithPartialName("Microsoft.SharePoint.Client")

        # Fixed to the TP SharePoint site, this could be parametrized in the 'Param' section
        [String] $sharepointSite = "$($telematics_sharepoint)"
        [String] $documentLibrary = "Project Documents"                                               # List from the Document Libraries

        # Initialization required for validations
        [Microsoft.SharePoint.Client.Web] $web                                                        # Web interface to used on the SP site
        [Microsoft.SharePoint.Client.List] $docs = $null                                              # Stores the SP Document Libraries
        [Microsoft.SharePoint.Client.File] $theFile = $null                                           # Holds the file to be checked-in
        [Microsoft.SharePoint.Client.ClientObjectCollection] $theFiles = $null                        # Holds the files to be checked
        [Microsoft.SharePoint.Client.ClientObjectCollection] $tmpCollection = $null                   # Temporal collection used to navigate through the site
    }
    Process
    {
        header1("Opening context")
        $context = New-Object Microsoft.SharePoint.Client.ClientContext($sharepointSite)
        $web = $context.Web
        $site = $context.Site
        $docs = $web.Lists.GetByTitle($documentLibrary)

        Write-Host "INFO: Opening context for `"$sharepointSite`""
        try
        {
            Load-Execute $context $docs
            Write-Host "Connected !" -foregroundcolor black -backgroundcolor Green
            Write-Host "Web contains $($docs.ItemCount) items."
        }
        catch
        {
            Write-Host "Impossible to reach $sharepointSite : bad password ?" -foregroundcolor black -backgroundcolor Red
            return
        }

        $List = $docs.RootFolder.Folders
        Load-Execute $context $List

        $Root_Directories_Number = $List.Count
        Write-Host "Scanning $Root_Directories_Number root folders"

        header1("Getting all Directories...")

        # Search in all folders contained as 'dir_include' in the configfile (.json)
        Write-Host("$global:IncludedFolders")
        $first = $true
        foreach($folder in $global:IncludedFolders)
        {
            Write-Host("Folder $folder")
            if ($first){
                $AllDirs =  Query_Folders $context $List $folder
                $first = $false
            } else {
                $AllDirs += Query_Folders $context $List $folder
            }
        }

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
            catch
            {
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
header2("Getting Documentation List")

#Set the rules to inspect the sharepoint (contained in a .json)
$config_file = Join-Path -Path $PSScriptRoot -ChildPath "$($filename_namingrules)"
If(!(test-path $config_file))
{
    Write-Host("Unable to find configuration file at: $config_file")
    return
}

Write-Verbose "Getting configurations from $config_file"
$json_naming_rule = (Get-Content $config_file)  -Join " " | ConvertFrom-Json
[String[]] $global:IgnoreFolders = $json_naming_rule.dir_ignore
Write-Verbose "Ignoring folders with $global:IgnoreFolders"
[String[]] $global:IncludedFolders = $json_naming_rule.dir_include
Write-Verbose "Accept folders with $global:IncludeFolders"
[String[]] $global:AcceptFiles = $json_naming_rule.file_extension
Write-Verbose "Ignoring extensions different than: $global:AcceptFiles"
[String[]] $global:IgnoredFiles = @("draft")
Write-Verbose "Ignoring files that contain the following texts in name: $global:IgnoredFiles"
[String[]] $global:ProjectPrefixes = $json_naming_rule.project_prefix
Write-Verbose "Verifying files contains one of these prefixes: $global:ProjectPrefixes"
[String[]] $global:ExternalFiles = $json_naming_rule.external_files
Write-Verbose "External files to be ignored: $global:ExternalFiles"

# Connect to the Sharepoint and download the metadata for required files
# which are populated in $global:csv_contents
Inspect_Dir

header2("Downloading documentation")
Write-Host("Downloadind $(($global:csv_contents).Length) documents...")

# Get the common url/path for remote and local resources
$remotePath = "$($telematics_sharepoint)/Project Documents"
$localPath = Join-Path -Path $PSScriptRoot -ChildPath "$($filename_docdir)"

# Prepare the WebClient object needed to Download files
$WebClient = New-Object System.Net.WebClient
$WebClient.UseDefaultCredentials=$true

# Iterate over available metadata, extract the filenames and download resources
$global:csv_contents | Sort-Object -property Filename | Select-Object -property Filename | Foreach-Object {
    $filename = $_.PSObject.Properties["Filename"].Value
    $filename_short = ($filename).Replace("/content/11000788/Project Documents/","")
    $filename_short_win = ($filename_short).Trim("/","\")
    $localFullPath = Join-Path -Path $localPath -ChildPath $filename_short_win
    $remoteFullPath = "$remotePath/$filename_short_win"

    Write-Verbose("$remoteFullPath")
    Write-Verbose("$localFullPath")

    # First, create folders if needed
    $filename_single = ($localFullPath).Split("\")[-1]
    $path = ($localFullPath).Replace("$filename_single","")
    If(!(test-path $path))
    {
        New-Item -ItemType Directory -Force -Path $path
    }

    $WebClient.DownloadFile( $remoteFullPath, $localFullPath )
}

# Write manifest file with the metadata of downloaded files (TODO: Saving csv to a file could be a function)
$manifest_name = Join-Path -Path $PSScriptRoot -ChildPath "$($filename_docdir)"
$manifest_name = Join-Path -Path $manifest_name -ChildPath "$($filename_report)"

$map = [ordered]@{
    Filename = [string]
    Version = [string]
    Status = [string]
    Author_Email = [string]
    Editor_Email = [string]
}

$global:csv_contents | Sort-Object -property Filename | Select-Object -property Filename,Version,Status,Author_Email,Editor_Email | foreach {
    $import = $_
    $map.GetEnumerator() | ForEach -begin {
        $hash = [ordered]@{}
    } -process {
        $hash.Add($_.key,$import.$($_.key) -AS $_.value )
    } -end {
        New-Object -TypeName PSObject -Property $hash
    }
} | Out-File $manifest_name

Write-Host("Manifest of downloaded files saved locally to: $manifest_name")

# Compress and upload documentation
header2("Uploading Documentation to $telematics_docdir")

If (Test-Path $release_docdir){
    $filepath_zip = "$release_docdir\$filename_docdir.zip"

    Add-Type -assembly "system.io.compression.filesystem"
    [io.compression.zipfile]::CreateFromDirectory("$localPath","$filepath_zip")
    Write-Host("External documetation uploaded to: $filepath_zip")
}else{
    Write-Error "$realease_docdir does not exist! in remote server"
    exit 1
}
