[cmdletbinding()]
Param
(
    [Parameter(Mandatory=$true,  Position=0)] [String] $Release,
    [Parameter(Mandatory=$true,  Position=1)] [String] $Baseline,
    [Parameter(Mandatory=$false, Position=2)] [String] $FileName
)

<#
.Synopsis
    Command used to test if the context applied the desired changes to the SP site
.DESCRIPTION
    In order to work with the Microsoft.SharePoint.Client object we need to communicate with the context set for the SP site.
    One way to confirm if the object was synced with the latest response from the context is verifying the response from the server, if it's null then we have no response
.EXAMPLE
    found $Object_to_be_loaded $Item_Name
#>
function found
{
    Param
    (
        [Microsoft.SharePoint.Client.ClientObject] $theThing,
        [String] $theThingName
    )

    if ($theThing -eq $null)
    {
        $message = [String]::Format('ERROR: "{0}" item not found', $theThingName)
        Write-Output $message
        Exit(1)
    }
} #end function

<#
.Synopsis
    Updates the object to be used, checking against the last update on the SP site
.DESCRIPTION
    Before applying any change to the SP objects stored on the site we nee to create and load local objects.
    To do this we need to sync the current objects with the current context for the SharePoint site and then apply the queries.
.EXAMPLE
    Load-Execute -context $ClientContext -objectToLoad $Collection
#>
function Load-Execute
{
    Param
    (
        [Microsoft.SharePoint.Client.ClientContext] $context,
        [Microsoft.SharePoint.Client.ClientObject] $objectToLoad
    )
    $context.Load($objectToLoad)
    $context.ExecuteQuery()
}

function header
{
    Param
    (
        [String] $message
    )

    Write-Output "`n========================================================================"
    Write-Output "$($message)"
    Write-Output "========================================================================`n"
}

<#
.Synopsis
    Cmdlet used to automatically check-in a file into the SharePoint site
.DESCRIPTION
    By using the Microsoft.SharePoint.Client shared library we're able to check in files to a fixed location using a composed path.
    We're assuming tha the file was already copied to the SP site b using an UNC path, otherwise the script will try cop the file to the composed path.
.EXAMPLE
    CheckIn-File.ps1 Platform_Apps/1.0 PLATFORM_APPS_V01.06.19_M01 PLATFORM_APPS_V01.06.19_M01.7z 
#>
function CheckIn-File
{
    [CmdletBinding()]
    [OutputType([int])]
    Param
    (
        [Parameter(Mandatory=$true,  Position=0)] [String] $Release,
        [Parameter(Mandatory=$true,  Position=1)] [String] $Baseline,
        [Parameter(Mandatory=$false, Position=2)] [String] $FileName
    )

    Begin
    {
        header("Setting environment")
        # Load the shared library, we're assuming it was previously installed in the client machine
        [System.Reflection.Assembly]::LoadWithPartialName("Microsoft.SharePoint.Client")

        [String]  $checkinComment = "Automated check-in"
        [Boolean] $singleFile = $FileName -eq $Null

        # Fixed to the ETP SharePoint site, this could be parametrized in the 'Param' section
        [String] $uncPath = "Z:\"                                                                     # UNC path used to copy the files
        [String] $sharepointSite = "https://cws3.conti.de/content/11000788"                           # Sharepoint URL path
        [String] $documentLibrary = "Project Documents";                                              # List from the Document Libraries

        # SharePoint variables
        [String] $Release = $Release.Split('/')[0]                                                    # Remove leading '<RELEASE>/1.0 or <RELEASE>/base'
        # this is the real name in SP for ETP_Plus -> 'ETP Plus'
        $Release = if ($Release -ieq 'ETP_PLUS') { $Release.Replace('_',' ') } else { $Release }
        [String[]] $InternalScope = @("Vehicle_Micro", "NAD_APP_Framework", "Platform_Apps", "Tvip_VuC", "Tvip_Tools", "tvip_micro")
        [String] $Scope = if($Release -iin $InternalScope) { "Internal" } else { "Public" }           # Internal or public depending of the release
        [String] $fullPath = [System.IO.Path]::Combine($uncPath, $documentLibrary)                    # Display value to be shown at the end of the script
        if ($singleFile)
        { 
            [String[]] $SharepointFolders = @("Releases", $Scope, $Release, $Baseline,$FileName)  # Path to navigate, the order is important
        } 
        else
        {
            [String[]] $SharepointFolders = @("Releases", $Scope, $Release, $Baseline)            # Path to navigate, the order is important
        }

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
        header("Opening context")
        $context = New-Object Microsoft.SharePoint.Client.ClientContext -ArgumentList @($sharepointSite)
        $web = $context.Web
        $docs = $web.Lists.GetByTitle($documentLibrary)

        
        # Root folder
        Write-Output "INFO: Opening context for `"$sharepointSite/$documentLibrary`""        
        $rootList = $docs.RootFolder.Folders
        Load-Execute $context $rootList
        $tmpCollection = $rootList
        
        # iguess this could be a method
        Write-Output "Uploading single-fine: $($singleFile)"
        if ($singleFile)
        {
            # Search through folders in the document library
            foreach($Folder in $SharepointFolders)
            {
                $fullPath = [System.IO.Path]::Combine($fullPath, $Folder)
                Write-Output "INFO: Checking for object: $fullPath"
                $collection = $tmpCollection | ? {$_.Name -ieq $Folder}       # This block assumes that the objects will be unique
                if($collection -eq $null) {
                    Write-Output "File not available: $fullPath"
                    Exit(1)
                }
                if ($Folder -eq $SharepointFolders[-1])                       # if the current object is the the file to be checked-in
                {
                    $theFile = $collection[-1]
                }
                # with multiple archive this is getting one level upper
                elseif($Folder -eq $SharepointFolders[-2])                    # the current object is the last directory
                {
                    $tmpCollection = $collection.Files
                }
                else                                                          # it's not the last directory
                {
                    $tmpCollection = $collection.Folders
                }
                Load-Execute $context $tmpCollection         # TODO: can't found cmdlet be included inside 'Load-Execute'???
                found $tmpCollection $Folder                 # Error check
            } #end foreach
        } #end if singleFile
        else
        {
            # Search through folders in the document library
            foreach($Folder in $SharepointFolders)
            {
                $fullPath = [System.IO.Path]::Combine($fullPath, $Folder)
                Write-Output "INFO: Checking for object: $fullPath"
                $collection = $tmpCollection | ? {$_.Name -ieq $Folder}       # This block assumes that the objects will be unique
                if ($Folder -eq $SharepointFolders[-1])
                {
                    $theFiles = $collection.Files
                }
                else
                {
                    $tmpCollection = $collection.Folders
                }
                Load-Execute $context $tmpCollection         # TODO: can't found cmdlet be included inside 'Load-Execute'???
                found $tmpCollection $Folder                 # Error check
            } #end foreach
        }# end else singleFile
    }
    End
    {
        header("Check in/out process")
        # Here's the interesting part

        if($singleFile){
            Check-Single -fullPath $fullPath -theFile $theFile -CopyLocal
        } #end if singleFile
        else
        {
            Load-Execute $context $theFiles
            foreach($file in $theFiles)
            {
                $FileName = $file.Name
                $thefilePath = [System.IO.Path]::Combine($fullPath, $FileName)
                header "File: $($FileName)"
                Check-Single -fullPath $thefilePath -theFile $file -CopyLocal
            }
        } #end else singleFile
    }
}

function Check-Single
{
    [CmdletBinding()]
    Param(
        [Parameter(Mandatory=$true,  Position=0)] [String] $fullPath,
        [Parameter(Mandatory=$true,  Position=1)] [Microsoft.SharePoint.Client.File] $theFile,
        [Switch] $CopyLocal
    )
    try
    {
        $FileName = $theFile.Name
        Write-Output "INFO: Checking-out file `t`"$($Filename)`""
        # using try-catch as if-else is wrong :'(
        # if the file it's already on check-out, probably the file has just been copied to the SP site
        $theFile.CheckOut()
        Load-Execute $context $theFile        
        if($CopyLocal) {
            Write-Output "INFO: looking for a local version of $($FileName)"
            if (Test-Path -Path $FileName){
                Write-Output "INFO: Copying local version"
                Copy-Item $FileName $fullPath
            }
            else { Write-Output "INFO: local file not found $($FileName)" }
        }
    }        
    catch [Microsoft.SharePoint.Client.ServerException]
    {
        $checkinComment = "Automated check-in for initial version"
        $message = [String]::Format("INFO: The file {0} was already on check out", $FileName)
        Write-Output $message
    }

    Write-Output "INFO: Checking-in file:  `t`"$($fullPath)`""
    $theFile.CheckIn($checkinComment, 0)  # MajorCheckIn = 1
    Load-Execute $context $thefile
}

# Main Routine 

$PSBoundParametersCount = $PSBoundParameters.Count
if($PSBoundParametersCount -eq 2){
    CheckIn-File $Release $Baseline
} else {
    CheckIn-File $Release $Baseline $FileName
}
