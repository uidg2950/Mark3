<#
.Synopsis
    Common use Functions and variables
#>
# Release Plan Columns mapping
$vector_rrr_date=6
$eb_rrr_date=7
$sax15m_release_label_column=10

$modem_label_column=11
$tvip_label_column=12
$tvip_eb_label_column=12
$imx_label_column=13

$tvip_xl_label_column=14
$qualcomm_baseline_column=15
$requirements_baseline_column=16
$architecture_baseline_column=17
$svn_number=18

$metrics_due_date_column=19
$arch_prefix = "FERMI_ARC"

Export-ModuleMember -Variable sax15m_release_label_column, tvip_label_column, imx_label_column
Export-ModuleMember -Variable modem_label_column, tvip_xl_label_column, tvip_eb_label_column
Export-ModuleMember -Variable qualcomm_baseline_column, requirements_baseline_column
Export-ModuleMember -Variable architecture_baseline_column
Export-ModuleMember -Variable metrics_due_date_column, first_release_row, arch_prefix
Export-ModuleMember -Variable vector_rrr_date, eb_rrr_date