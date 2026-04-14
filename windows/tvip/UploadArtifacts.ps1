#
#     Copy and upload file
#
Param
(
    [Parameter(Mandatory=$true, Position=0)] [String] $RELEASE_ID,
    [Parameter(Mandatory=$true, Position=1)] [String] $BASELINE_NAME
)

#script variables
[String[]] $InternalScope = @("Vehicle_Micro", "Nad_App_Framework", "Platform_Apps", "Tvip_VuC", "Tvip_Tools", "tvip_micro")


[String] $RELEASE_ID = $RELEASE_ID.split('/')[0]
[String] $SOURCE = "\\dpfs02p001.automotive-wan.com\didt6639\TELEMATICS_PLATFORM\Jenkins\Documents\$($RELEASE_ID)\$($BASELINE_NAME)"
[String] $SCOPE = if($RELEASE_ID -in $InternalScope) { "Internal" } else { "Public" }              # Internal or public depending of the RELEASE_ID
[String] $DESTINATION = "Z:\Project Documents\Releases\$($SCOPE)\$($RELEASE_ID)\$($BASELINE_NAME)"

Write-Host
Write-Host
Write-Host "*******************************************************************"
Write-Host "RELEASE_ID     = $RELEASE_ID"
Write-Host "BASELINE_NAME  = $BASELINE_NAME"
Write-Host "SOURCE         = $SOURCE"
Write-Host "DESTINATION    = $DESTINATION"
Write-Host "*******************************************************************"
Write-Host

Write-Host
Write-Host "Promote files from $($SOURCE) "
Write-Host

[System.IO.FileInfo[]] $files = Get-ChildItem -File $SOURCE | Where { $_.Length -GT 0 }

foreach($file in $files)
{    
    Write-Host "***********************************************"
    Write-Host "          $file"
    Write-Host "***********************************************"
    # TODO: Check-out the files before copying
    Copy-Item -Path $file.FullName -Destination "$DESTINATION" -Verbose
    Write-Host `n`n
}


# Check-in
Write-Host "Checking-in files"

$CMD =  "telematics-cm\windows\CheckIn-File.ps1"
$ARGS =  @($RELEASE_ID, $BASELINE_NAME)
Write-Host "$CMD $ARGS"
& "$CMD" $ARGS[0] $ARGS[1] $ARGS[2]


Write-Host "========================END===================="
