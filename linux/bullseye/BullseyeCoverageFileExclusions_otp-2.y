# *****************************************************************************
# *
# *   (c) 2016 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename: BullseyeCoverageFileExclusions
# *
# *   Description: List of patterns to be excluded from analysis and reports
# *
# *
# *
# *   Revision History:
# *
# *   CR#    Author           Date          Description of Change(s)
# *   -----  -------------    ----------    -----------------------------------
# *          R. Ortega        07/20/2015    Initial version
# *          A. Quintero      08/10/2015    Adding qmi_cust_nad_metrics.c and qmi_cust_app_dtmf.c
# *          A. Quintero      08/18/2015    Adding conti-swl notifier
# *          R. Ortega        10/15/2015    Adding legacy code
# *          R. Ortega        01/19/2016    Adding generated code
# *          D. Delgado       02/09/2016    Adding dss_test_main.c,wmsts.c and cust_app_qmi_svc/test
# *   3872   D. Delgado       02/12/2016    Adding conti-boot/
# *   3928   A. Quintero      02/17/2016    Rename file to BullseyeCoverageFileExclusions
# *   3992   R. Ortega        02/23/2016    Adding ipc, location-mgr, pdc-client, psapcall and wifi
# *   4016   R. Ortega        02/24/2016    Adding unsopported functions for audio and media engine
# *   4043   C. Torres        02/26/2016    Adding unused code
# *   4069   R. Ortega        02/26/2016    Adding NAD generated and unsupported code
# *   3919   D. Delgado       02/29/2016    Split exclusions file and add conti-swl
# *   4211   O. Lopez         03/17/2016    Adding NADIF 3GPP2 and NAD Mobis specific functionality
# *   4311   R. Ortega        03/30/2016    Adding generated and test code for otp-2.y modules
# *   6289   R. Ortega        08/25/2016    Replacing conti-libcas-me file paths
# *****************************************************************************
# Compiler and run time errors
exclude function conti/conti-nad/cust_app_qmi_svc/qmi_cust_file_explorer.c:file_get_thread_main(void*)
exclude function conti/audio-controller/plugins/qcom/src/qcom_plugin.c:parse_ucm_cfg(const char*)
# Test and Doc folders
exclude folder conti/conti-swl/src/tst/
exclude folder conti/conti-swl/notifier/test/
exclude folder conti/audio-controller/test/
exclude folder conti/mms/test/
exclude folder conti/mms/doc/
exclude folder conti/conti-nadif/src/tst/
exclude folder conti/conti-nad/wap_monitor/test/
exclude folder conti/conti-nad/cust_app_qmi_svc/diag_filtered_logging/test/
exclude folder conti/conti-libcas-me/test/
exclude folder conti/conti-nad/cust_app_qmi_svc/test/
exclude folder conti/conti-tp-common/test/
exclude folder conti/conti-time-mgr/test/
exclude folder conti/conti-power-mgr/test/
exclude folder conti/conti-persistence/pcl/test/
exclude folder conti/conti-persistence/admin/test/
exclude folder conti/conti-location-mgr/test/
exclude folder conti/conti-ipc/test/
exclude folder conti/conti-apm/test/
exclude folder conti/conti-factory-test/test/
# Test code
exclude source conti/conti-nad/wap_monitor/dss_test_main.c
exclude source conti/conti-swl/src/update_agents/innopath/dua_update_agent_test.c
exclude source conti/conti-nad/wap_monitor/conftest.c
exclude source conti/conti-nad/cust_app_qmi_svc/conftest.c
# Unused code
exclude source conti/conti-nad/wap_monitor/parse_fota/wmsts/wmsts.c
exclude source conti/conti-nad/cust_app_qmi_svc/qmi_cust_nad_metrics.c
exclude source conti/conti-nad/cust_app_qmi_svc/qmi_cust_app_dtmf.c
#conti-swl obsolete functionality
exclude function conti/conti-swl/src/inc/imgmgr_core.h:strip_nl(char*)
# Media Engine obsolete functionality
exclude function conti/conti-libcas-me/plugins/libme-qcomm-alsa/src/libme_qcomm_alsa.c:libmeBrowseDVDMenu(const pipeline_handle_t,const mms_request_type,const uint32_t)
exclude function conti/conti-libcas-me/plugins/libme-qcomm-alsa/src/libme_qcomm_alsa.c:libmeRipDiskContent(pipeline_handle_t,const mms_request_type,const char*,const char*,const int32_t)
exclude function conti/conti-libcas-me/plugins/libme-qcomm-alsa/src/libme_qcomm_alsa.c:libmeGetArtwork(const char*,const uint32_t,const char*,const uint32_t,uint32_t*,int32_t*)
exclude function conti/conti-libcas-me/plugins/libme-qcomm-alsa/src/libme_qcomm_alsa.c:libmeEnableVideo(pipeline_handle_t)
exclude function conti/conti-libcas-me/plugins/libme-qcomm-alsa/src/libme_qcomm_alsa.c:libmeReconfigureDisplayDevice(pipeline_handle_t,const char*)
exclude function conti/conti-libcas-me/plugins/libme-qcomm-alsa/src/libme_qcomm_alsa.c:libmeNavigate(pipeline_handle_t,const MediaEngineNavType_t)
exclude source conti/conti-libcas-me/include/libcas_me.h
# Audio Controller obsolete functionality
exclude function conti/audio-controller/daemon/src/audioctrl_policy_parser.c:audioctrl_get_source_sink_by_name(AUDIOCTRL_SOURCE_t*,const char*)
exclude function conti/audio-controller/daemon/src/audioctrl_policy_parser.c:audioctrl_change_source_mixable(AUDIOCTRL_SOURCE_t*,const char*,const uint8_t)
exclude function conti/audio-controller/daemon/src/audioctrl_policy_parser.c:audioctrl_change_source_volume(AUDIOCTRL_SOURCE_t*,const char*,uint32_t,AUDIOCTRL_VOLUME_t*)
exclude function conti/audio-controller/daemon/src/audioctrl_policy_parser.c:audioctrl_free_source_list(AUDIOCTRL_SOURCE_t**)
exclude function conti/audio-controller/daemon/src/audioctrl_policy_parser.c:audioctrl_remove_source_node(AUDIOCTRL_SOURCE_t**,const char*)
exclude function conti/audio-controller/daemon/src/audioctrl_policy_parser.c:audioctrl_get_source_channels_by_name(AUDIOCTRL_SOURCE_t*,const char*,ac_channels*)
exclude function conti/audio-controller/daemon/src/audioctrl_policy_parser.c:audioctrl_change_source_name(AUDIOCTRL_SOURCE_t*,const char*,const char*)
exclude function conti/audio-controller/daemon/src/audioctrl_connection_mgmt.c:client_info_cb(char*,int32_t*,int32_t*)
exclude function conti/audio-controller/daemon/src/audioctrl_connection_mgmt.c:client_removed_cb(int32_t*)
exclude function conti/audio-controller/daemon/src/audioctrl_gdbus.c:get_priority(AudioctrlIface*,GDBusMethodInvocation*,gchar*,guint*)
exclude function conti/audio-controller/daemon/src/audioctrl_gdbus.c:on_audioctrl_name_lost(GDBusConnection*,const gchar*,gpointer)
# NAD unsupported functionality
exclude source conti/conti-nad/wap_monitor/parse_fota/wmsts/bit.c
exclude function conti/conti-nad/cust_app_qmi_svc/custom_qmi_diag_util.c:copy_evdo_log_to_qmi_struct(qmi_cdma_debug_info_t*,hdrlog_debug_display_logging_type*)
exclude function conti/conti-nad/cust_app_qmi_svc/custom_qmi_diag_util.c:copy_evdo_sector_log_to_qmi_struct(qmi_cdma_debug_info_t*,Hdrlog_Sector_Info_Type*)
exclude function conti/conti-nad/cust_app_qmi_svc/custom_qmi_diag_util.c:copy_evdo_session_attempt_log_to_qmi_struct(qmi_cdma_debug_info_t*,Hdrlog_Session_Attempt_Type*)
exclude function conti/conti-nad/cust_app_qmi_svc/custom_qmi_diag_util.c:copy_pctrl_log_to_qmi_struct(qmi_cdma_debug_info_t*,log_rev_pctrl_type*)
#Mobis specific functionality
exclude function conti/conti-nad/cust_app_qmi_svc/qmi_cust_onchip_sim.c:qmi_cust_onchip_sim_cdma_disable(void)
exclude function conti/conti-nad/cust_app_qmi_svc/qmi_cust_onchip_sim.c:onchip_sim_cdma_disable_response(client_info_type*,qmi_req_handle,int,void*,int,void*)
exclude function conti/conti-nad/cust_app_qmi_svc/qmi_cust_onchip_sim.c:onchip_sim_lte_disable_response(client_info_type*,qmi_req_handle,int,void*,int,void*)
exclude function conti/conti-nad/cust_app_qmi_svc/qmi_cust_onchip_sim.c:qmi_cust_onchip_sim_lte_disable(void)
exclude function conti/conti-nad/cust_app_qmi_svc/qmi_cust_onchip_sim.c:qmi_cust_onchip_sim_cdma_enable(void)
exclude function conti/conti-nad/cust_app_qmi_svc/qmi_cust_onchip_sim.c:qmi_cust_onchip_sim_lte_enable(void)
exclude function conti/conti-nad/cust_app_qmi_svc/qmi_cust_onchip_sim.c:onchip_sim_store_state(uint8_t,uint8_t,nas_rtre_cfg_enum_v01)
# NADIF unsupported functionality
exclude function conti/conti-nadif/src/nadif_qmi_cmd_dtmf.c:nadif_qmi_dtmf_set_rx_detection_req(NADIF_RQST_DATA*)
exclude function conti/conti-nadif/src/nadif_qmi_cmd_dtmf.c:nadif_qmi_dtmf_set_rx_detection_resp(NADIF_RESP_DATA*,NADIF_RQST_DATA*)
exclude function conti/conti-nadif/src/nadif_qmi_cmd_dtmf.c:nadif_feature_set_rx_detection_notif(NADIF_RQST_DATA*,NADIF_RESULT)
exclude function conti/conti-nadif/src/nadif_qmi_cmd_dtmf.c:nadif_qmi_dtmf_cust_rx_ind(NADIF_RESP_DATA*,NADIF_RQST_DATA*)
exclude function conti/conti-nadif/src/nadif_qmi_cmd_dtmf.c:nadif_dtmf_get_digit_tone(uint32,uint32,uint8*)
exclude function conti/conti-nadif/src/nadif_qmi_cmd_dtmf.c:nadif_dtmf_off_length_qmi_to_nadif(uint32)
exclude function conti/conti-nadif/src/nadif_qmi_cmd_dtmf.c:nadif_dtmf_on_length_qmi_to_nadif(uint32)
exclude function conti/conti-nadif/src/nadif_client.c:NADIF_dtmf_set_tone_detection(NOTIFICATION_REQUEST_DATA*,boolean)
exclude function conti/conti-nadif/src/nadif_main.c:OnNADIF_FW_UPDATE_COMPLETE(SME_OBJ_T*,SME_EVENT_T*)
exclude function conti/conti-nadif/src/nadif_main.c:OnNADIF_NAD_READY_LINE_UPDATE(SME_OBJ_T*,SME_EVENT_T*)
exclude function conti/conti-nadif/src/nadif_main.c:OnNADIF_NAD_STATUS_LINE_UPDATE(SME_OBJ_T*,SME_EVENT_T*)
exclude function conti/conti-nadif/src/nadif_main.c:OnSME_FW_UPDATE_EVENT_TIMER(SME_OBJ_T*,SME_EVENT_T*)
exclude function conti/conti-nadif/src/nadif_qmi_cmd_sms.c:nadif_qmi_wms_get_transport_layer_info_req(NADIF_RQST_DATA*)
exclude function conti/conti-nadif/src/nadif_qmi_cmd_sms.c:nadif_qmi_wms_get_transport_layer_info_resp(NADIF_RESP_DATA*,NADIF_RQST_DATA*)
exclude function conti/conti-nadif/src/nadif_qmi_cmd_sms.c:nadif_qmi_wms_get_routes_req(NADIF_RQST_DATA*)
exclude function conti/conti-nadif/src/nadif_qmi_cmd_sms.c:nadif_qmi_wms_get_routes_resp(NADIF_RESP_DATA*,NADIF_RQST_DATA*)
exclude function conti/conti-nadif/src/nadif_client.c:NADIF_modem_get_component_diagnostics(NOTIFICATION_REQUEST_DATA*,NADIF_COMPONENT)
exclude function conti/conti-nadif/src/nadif_client.c:NADIF_net_get_signal_quality(NOTIFICATION_REQUEST_DATA*,NADIF_SIG_QUAL_DATA*)
exclude function conti/conti-nadif/src/nadif_client.c:NADIF_sms_get_sca(NOTIFICATION_REQUEST_DATA*)
# NADIF 3GPP2 unsupported functionality
exclude function conti/conti-nadif/src/nadif_common_func.c:nadif_cdma_decode_ascii(char**,NADIF_SMS_DATA*,uint8)
exclude function conti/conti-nadif/src/nadif_common_func.c:nadif_cdma_decode_bin(char**,NADIF_SMS_DATA*,uint8)
exclude function conti/conti-nadif/src/nadif_common_func.c:nadif_cdma_decode_pdu(char*,NADIF_SMS_DATA*)
exclude function conti/conti-nadif/src/nadif_common_func.c:nadif_cdma_encode_bin(uint8,NADIF_SMS_DATA*,char**)
exclude function conti/conti-nadif/src/nadif_qmi_cmd_data.c:nadif_data_capability_3gpp2_qmi_to_nadif(uint32)
exclude function conti/conti-nadif/src/nadif_qmi_cmd_data.c:nadif_data_mip_key_state_qmi_to_nadif(uint32)
exclude function conti/conti-nadif/src/nadif_qmi_cmd_data.c:nadif_qmi_wds_get_active_mip_profile_req(NADIF_RQST_DATA*)
exclude function conti/conti-nadif/src/nadif_qmi_cmd_data.c:nadif_qmi_wds_get_active_mip_profile_resp(NADIF_RESP_DATA*,NADIF_RQST_DATA*)
exclude function conti/conti-nadif/src/nadif_qmi_cmd_data.c:nadif_qmi_wds_read_mip_profile_req(NADIF_RQST_DATA*)
exclude function conti/conti-nadif/src/nadif_qmi_cmd_data.c:nadif_qmi_wds_read_mip_profile_resp(NADIF_RESP_DATA*,NADIF_RQST_DATA*)
exclude function conti/conti-nadif/src/nadif_qmi_cmd_data.c:nadif_qmi_wds_set_active_mip_profile_req(NADIF_RQST_DATA*)
exclude function conti/conti-nadif/src/nadif_qmi_cmd_data.c:nadif_qmi_wds_set_active_mip_profile_resp(NADIF_RESP_DATA*,NADIF_RQST_DATA*)
exclude function conti/conti-nadif/src/nadif_qmi_cmd_data.c:nadif_qmi_wds_modify_mip_profile_req(NADIF_RQST_DATA*)
exclude function conti/conti-nadif/src/nadif_qmi_cmd_data.c:nadif_qmi_wds_modify_mip_profile_resp(NADIF_RESP_DATA*,NADIF_RQST_DATA*)
# Legacy code
exclude folder conti/mms/
exclude folder conti/avutility-player/
exclude folder conti/conti-pdc-client/
exclude folder conti/conti-psapcall/
exclude folder conti/conti-wifi/
exclude folder conti/conti-tools/
# APP auto-generated code
exclude source conti/audio-controller/daemon/src/audioctrl-ifc-generated.c
exclude source conti/conti-swl/notifier/swl-notify-generated.c
exclude source conti/conti-location-mgr/daemon/src/locationmgr-ifc-generated.c
exclude source conti/avutility-player/src/mm-playback-generated.c
exclude source conti/avutility-player/src/mm-tracklist-generated.c
exclude source conti/avutility-player/src/mm-core-generated.c
exclude source conti/avutility-player/src/mm-capture-generated.c
exclude source conti/conti-ipc/src/vcs-dbus-generated.c
exclude source conti/conti-swl/src/update_agents/innopath/src/conti-swl-dua-ua-ifc-generated.c
exclude source conti/conti-time-mgr/daemon/src/timemgr-ifc-generated.c
exclude source conti/conti-apm/daemon/src/conti-apm-ifc-generated.c
exclude source conti/conti-power-mgr/daemon/src/lifecycle-ifc-generated.c
exclude source conti/conti-persistence/admin/src/pas-ifc-generated.c
exclude source conti/conti-persistence/pco/src/pco-ifc-generated.c
# NAD auto-generated code
exclude source conti/conti-nad/cust_app_qmi_svc/idl_files/cust_app_qmi_service_v02.c
exclude source conti/conti-nad/cust_app_qmi_svc/idl_files/cust_mdm_qmi_service_v01.c
exclude source conti/conti-nad/cust_app_qmi_svc/network_access_service_v01.c
# Host code folders
exclude folder conti/conti-boot/
#Qualcomm Code
exclude folder qualcomm/qcom-bsp/
exclude folder qualcomm/qcom-modem/modem_proc/core/
