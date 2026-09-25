<#
.Synopsis
    Common use Functions and variables
#>
# Release Plan Columns mapping
$sax15m_release_label_column=9

$modem_label_column=10
$tvip_label_column=11
$imx_label_column=12

$tvip_xl_label_column=13
$qualcomm_baseline_column=14
$requirements_baseline_column=15
$architecture_baseline_column=16
$svn_number=17
$reqs_arch_baseline_date_column=18
$metrics_due_date_column=19
$arch_prefix = "FERMI_ARC"

Export-ModuleMember -Variable sax15m_release_label_column, tvip_label_column, imx_label_column
Export-ModuleMember -Variable modem_label_column, tvip_xl_label_column
Export-ModuleMember -Variable qualcomm_baseline_column, requirements_baseline_column
Export-ModuleMember -Variable architecture_baseline_column, reqs_arch_baseline_date_column
Export-ModuleMember -Variable metrics_due_date_column, first_release_row, arch_prefix
