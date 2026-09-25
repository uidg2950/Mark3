#
#     Copy and upload file
#

#script variables
[String[]] $InternalScope = @("Vehicle_Micro", "Nad_App_Framework", "Platform_Apps", "Tvip_VuC", "Tvip_Tools", "tvip_micro")


[String] $RELEASE = $Env:RELEASE.split('/')[0]
[String] $BASELINE_NAME = $Env:BASELINE_NAME
[String] $WORKSPACE = $Env:WORKSPACE
[String] $SOURCE = "\\dpfs01p1.auto.contiwan.com\didt6639\TELEMATICS_PLATFORM\Jenkins\Documents\$($RELEASE)\$($BASELINE_NAME)"
[String] $SCOPE = if($Release -in $InternalScope) { "Internal" } else { "Public" }              # Internal or public depending of the release
[String] $DESTINATION = "Z:\Project Documents\Releases\$($SCOPE)\$($RELEASE)\$($BASELINE_NAME)"

Write-Host
Write-Host
Write-Host "*******************************************************************"
Write-Host "RELEASE        = $RELEASE"
Write-Host "BASELINE_NAME  = $BASELINE_NAME"
Write-Host "SOURCE         = $SOURCE"
Write-Host "DESTINATION    = $DESTINATION"
Write-Host "WORKSPACE      = $WORKSPACE"
Write-Host "*******************************************************************"
Write-Host
Write-Host


$files = @(
            ".html",
            "_build.log",
#           "_warnings.log",
#            "_MF.xls",
            ".7z"
        )

if(-not ($Release -in $InternalScope))
{
    $files = $files + "_ICD.7z"
}


foreach($file in $files)
{    
    $fileName = "$($BASELINE_NAME)$($file)"
    [System.IO.FileInfo] $filePath = [System.IO.Path]::Combine($SOURCE, $fileName)
    [System.IO.FileInfo] $destFile = [System.IO.Path]::Combine($DESTINATION, $fileName)

    Write-Host "***********************************************"
    Write-Host "          $fileName"
    Write-Host "***********************************************"
    Write-Host "Copy-Item -Path `"$($filePath.FullName)`" -Destination `"$workspace`""
    Copy-Item -Path "$filePath" -Destination "$workspace"
    Write-Host "Copy-Item -Path `"$($filePath.FullName)`" -Destination `"$destFile`""
    Copy-Item -Path "$filePath" -Destination "$destFile" 

    Write-Host
    Write-Host
}


# Check-in
Write-Host "Checking-in files"/

$CMD =  ".\windows\CheckIn-File.ps1"
$ARGS =  @($RELEASE, $BASELINE_NAME)
Write-Host "$CMD $ARGS"
& "$CMD" $ARGS[0] $ARGS[1] $ARGS[2]


Write-Host "========================END===================="
