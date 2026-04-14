# *****************************************************************************
# *
# *  (c) 2017-2022 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:  release_baselines_from_release_plan.ps1
# *
# *   Description:  Extracts the otp, tvip, line, requirements and architecture
# *                 labels from release plan. So ALL otp/tvip releases needed for
# *                 a certain Line release need to be included in the release plan.
# *                 For powershell 3.0.
# ******************************************************************************

[cmdletbinding()]
Param
(
	[Parameter(Mandatory=$true,  Position=0)] [String] $release,    # e.g. otp-1.y
	[Parameter(Mandatory=$true,  Position=1)] [String] $baseline    # e.g. otp-1.26.2.0
)

$ScriptDir = Split-Path -parent $MyInvocation.MyCommand.Path
Import-Module $ScriptDir\modules\utils.psm1
Import-Module $ScriptDir\modules\excel_utils.psm1

$arch_prefix = "OTP_ARC"

# Excel parameters
$spreadsheet_base_name = "$($variant.Get_Item($release))"
$spreadsheet_name = "$($spreadsheet_base_name)_$($today.Year)"

# In case of Development Build
$dev_baseline = $baseline
$tmp_baseline = $baseline
If ($baseline -match "devel"){
    $baseline_no_dev = $baseline.Replace("devel-","")
	$tmp_baseline = $baseline_no_dev
}

If ($variant.ContainsKey($release)){
	$excel = Open-Excel
	if ($excel -eq $null){
		Write-Error "Could not open Excel!"
		exit 1
	}
	Try {
		$workbook = Get-Workbook $excel $release_plan

		if($workbook -eq $null)
		{
			Write-Error "Could not get $release_plan"
			Close-Excel $excel
			exit 1
		}
		if (($release -like "*otp-sa?15m*") -or ($release -like "*conmod-sa?15m*") -or ($release -like "tvip_tresos*")){
			Write-Host "Overriding values for Fermi"
			Import-Module $ScriptDir\modules\fermi_overrides.psm1
			$app_release_label_column = $sax15m_release_label_column
			if ($release -like "tvip_tresos*"){
			    $lead_release_label_column = $tvip_eb_label_column
			    $rrr_date_column = $eb_rrr_date
			}
			else {
			    $lead_release_label_column = $sax15m_release_label_column
			    $rrr_date_column = $vector_rrr_date
			}
			#temporary fix for Fermi tabs that have not been reviewed yet
			if ($approved_fermi_tab_releases -notcontains $spreadsheet_base_name)
			{
				$spreadsheet_name = "$($spreadsheet_name)-DRAFT"
			}
		}
		else {
		    $lead_release_label_column = $app_release_label_column
		}
		Write-Host("Opening $($spreadsheet_name)")
		$spreadsheet = Get-Spreadsheet $workbook $spreadsheet_name


		$last_release_row = Get-SpreadsheetRowsCount $spreadsheet
		$line_label = ""
		$release_row = $first_release_row

		For ($row = $first_release_row; $row -le $last_release_row; $row++ ){
			#$otp  = (Get-Cell $spreadsheet $row $app_release_label_column).value2
			$lead  = (Get-Cell $spreadsheet $row $lead_release_label_column).value2
			#If (($otp) -eq ($tmp_baseline)){
			If (($lead) -eq ($tmp_baseline)){
				$line_label = (Get-Cell $spreadsheet $row $platform_label_column).text
				$reqs_label = (Get-Cell $spreadsheet $row $requirements_baseline_column).text
				$arch_label = (Get-Cell $spreadsheet $row $architecture_baseline_column).text
				$otp  = (Get-Cell $spreadsheet $row $app_release_label_column).value2
				$release_row = $row
				$row_color = (Get-Cell $spreadsheet $row $rrr_date_column).Interior.Color
				Write-Host "Main lead release label found: $tmp_baseline"
				Write-Host "otp release label found: $otp"
				Write-Host "Line label found: $line_label"
				Write-Host "Requirements baseline found: $reqs_label"
				Write-Host "Row: $release_row"
				Write-Host "Row color: $row_color"
				$arch_baseline = ""
				if (($release -like "*otp-sa?15m*") -or ($release -like "tvip_tresos*")){
					$arch_baseline = $arch_label
				}
				else {
					$arch_baselines = $arch_label.trim() -replace '[\r\n]',' '
					$arch_baselines = $arch_baselines.split()
					$arch_baselines | foreach { if ($_ -match $arch_prefix) {$arch_baseline = $_ }}
				}
				If ($arch_baseline -ne "" -And $arch_baseline -ne "-"){
					Write-Host "Architecture baseline: $arch_baseline"
				}
				else {
					Write-Host "Architecture baseline not found!"
				}
				if ($release -like "tvip_tresos*"){
				    $baseline = $otp  #For saving file
				}
				Break
			}
		}

		If ($line_label -ne "" -And $line_label -ne "-"){
			#Looking for all otp, imx and tvip values
			$line_base = $line_label -replace '\.\d+(_CW\d\d)*$',''

			$otp_label = ""
			$tvip_label = ""
			$imx_label = ""
			$tvip_xl_label = ""
			$tvip_eb_label = ""

			If ($dev_baseline -match "devel"){
				#For devel baselines we will get just that line values
				$otp_label = $dev_baseline
				$tvip = (Get-Cell $spreadsheet $row $tvip_label_column).text
				If ($tvip -ne "-"){
					Write-Host "$otp $tvip found! for $line_label"
					$tvip_label = $tvip
				}
				else{
					Write-Host "TVIP not found for $line_label : $tvip"
				}
			}
			else
			{
				For ($row = $release_row; $row -ge $first_release_row -And (Get-Cell $spreadsheet $row $rrr_date_column).Interior.Color `
					 -ne $blue -And (Get-Cell $spreadsheet $row $rrr_date_column).Interior.Color -ne $purple; $row-- ){
					$line = (Get-Cell $spreadsheet $row $platform_label_column).text

					#Append values
					$otp = (Get-Cell $spreadsheet $row $app_release_label_column).text
					if ($release -like "tvip_tresos*"){
					    $tvip = ""
						$tvip_eb = (Get-Cell $spreadsheet $row $tvip_eb_label_column).text
						Write-Host "$tvip_eb found! for $line_label"
						If ($tvip_eb_label -eq "" -and $tvip_eb -ne "-" -and $tvip_eb -ne ""){
							$tvip_eb_label = $tvip_eb
						}
						ElseIf (!($tvip_eb_label.split(",").contains($tvip_eb)) -and $tvip_eb -ne "-" -and $tvip_eb -ne ""){
							$tvip_eb_label = "$tvip_eb,$tvip_eb_label"
						}
						else{
							Write-Host("Skipping $($tvip_eb) as it is contained in $($tvip_eb_label) or is invalid!")
						}
					}
					else {
					    $tvip = (Get-Cell $spreadsheet $row $tvip_label_column).text
					}
					Write-Host "$otp $tvip found! for $line at row $row"
					$row_color = (Get-Cell $spreadsheet $row $platform_label_column).Interior.Color
					Write-Host "Row color: $row_color; Released color: $blue"
					if (($release -like "*otp-sa?15m*") -or ($release -like "tvip_tresos*")){
						$imx = (Get-Cell $spreadsheet $row $imx_label_column).text
						Write-Host "$otp $imx found! for $line_label"
						If ($imx_label -eq "" -and $imx -ne "-"){
							$imx_label = $imx
						}
						ElseIf (!($imx_label.split(",").contains($imx)) -and $imx -ne "-"){
							$imx_label = "$imx,$imx_label"
						}
						else{
							Write-Host("Skipping $($imx) as it is contained in $($imx_label) or is invalid!")
						}
						$tvip_xl = (Get-Cell $spreadsheet $row $tvip_xl_label_column).text
						Write-Host "$tvip_xl found! for $line_label"
						If ($tvip_xl_label -eq "" -and $tvip_xl -ne "-"){
							$tvip_xl_label = $tvip_xl
						}
						ElseIf (!($tvip_xl_label.split(",").contains($tvip_xl)) -and $tvip_xl -ne "-"){
							$tvip_xl_label = "$tvip_xl,$tvip_xl_label"
						}
						else{
							Write-Host("Skipping $($tvip_xl) as it is contained in $($tvip_xl_label) or is invalid!")
						}
					}
					If ($otp_label -eq ""){
						$otp_label = $otp
					}
					ElseIf (!($otp_label.Split(",").Contains($otp))) {
						$otp_label = "$($otp),$($otp_label)"
					}
					else {
						Write-Host("WARNING: Skipping $($otp) as is already in $($otp_label) or is invalid!")
					}
					If ($tvip_label -eq "" -and $tvip -ne "-"){
						$tvip_label = $tvip
					}
					ElseIf (!($tvip_label.Split(",").Contains($tvip)) -and $tvip -ne "-"){
						$tvip_label = "$($tvip),$($tvip_label)"
					}
					else{
						Write-Host("Skipping $($tvip) as it is contained in $($tvip_label) or is invalid!")
					}
				}
			}
			Write-Host "Found: $otp_label and $tvip_label"
		}
		ElseIf ($line_label -eq "-"){
			Write-Host "No Line label for $release, assigning just $tmp_baseline"
			$otp_label = $tmp_baseline
		}
		$workbook.Close($false)
	}
	Catch {
		Write-Error "Problems processing $release_plan"
		exit 1
	}
	Finally{
		Close-Excel $excel
	}

	if ($otp_label -eq $null){
		Write-Error "otp_label not found for $tmp_baseline and $release"
		exit 1
	}
	else{
	    $platform_name = "$($platform.Get_Item($release))"
		if ($release -eq "tvip_tresos"){
		    $release_save = "otp-sa415m-3.y"
		    $file_name = "line_versions_eb.txt"
		}
		ElseIf ($release -eq "tvip_tresos_le_2_1"){
		    $release_save = "otp-sa515m-le-2-1-3.y"
		    $file_name = "line_versions_eb.txt"
		}
		else {
		    $release_save = $release
			$file_name = "line_versions.txt"
		}
		$dir_name = "$telematics_docdir\$($release_save)\$baseline"
		If (!(Test-Path $dir_name)){
		    Write-Host "Creating $dir_name..."
			Try {
			    md $dir_name
			}
			Catch {
			    Write-Error "$dir_name could not be created!"
				exit 1
			}
		}

		header2("Creating $file_name under $dir_name...")
		$file_name = "$dir_name\$file_name"
		$text = "PLATFORM_NAME=$platform_name"
		$text | Out-File -FilePath $file_name -Encoding UTF8
		Write-Host $text
		$text = "OTP_BASELINE=$otp_label"
		$text | Out-File -FilePath $file_name -Encoding UTF8 -Append
		Write-Host $text
		if ($tvip_label -eq ""){
		    $tvip_label = "-"
		}
		$text = "TVIP_BASELINE=$tvip_label"
		$text | Out-File -FilePath $file_name -Encoding UTF8 -Append
		Write-Host $text
		$text = "REL_NAME=$line_label"
		$text | Out-File -FilePath $file_name -Encoding UTF8 -Append
		Write-Host $text
		if ($reqs_label -eq ""){
		    $reqs_label = "-"
		}
		$text = "REQ_BASELINE=$reqs_label"
		$text | Out-File -FilePath $file_name -Encoding UTF8 -Append
		Write-Host $text
		if ($arch_baseline -eq ""){
		    $arch_baseline = "-"
		}
		$text = "OTP_ARCH_BASELINE=$arch_baseline"
		$text | Out-File -FilePath $file_name -Encoding UTF8 -Append
		Write-Host $text
		if (($release -like "*otp-sa?15m*")-or ($release -like "tvip_tresos*")){
			if ($imx_label -eq ""){
				$imx_label = "-"
			}
			$text = "IMX_BASELINE=$imx_label"
			$text | Out-File -FilePath $file_name -Encoding UTF8 -Append
			Write-Host $text
			$text = "TVIP_XL_BASELINE=$tvip_xl_label"
			$text | Out-File -FilePath $file_name -Encoding UTF8 -Append
			Write-Host $text
		}
		if ($release -like "tvip_tresos*"){
			$text = "TVIP_EB_BASELINE=$tvip_eb_label"
			$text | Out-File -FilePath $file_name -Encoding UTF8 -Append
			Write-Host $text
		}
		Write-Host "$file_name has been created!"
	}
} else {
	Write-Error "$($release) is not defined in $($release_plan)"
	exit 1
}
