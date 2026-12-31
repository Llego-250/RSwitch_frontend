# Traceability Matrix, SRS v1.2

Each requirement in `RSwitch_SRS_v1.2.md` and the automated tests that prove it. `backend/tests/test_traceability.py` fails when a requirement is missing here or a test named here no longer exists.

- Backend tests are in `backend/tests/`. Run them with `python -m pytest` from `backend/`.
- **E2E** is `e2e/option1.spec.ts`, the browser test of the main workflow. Run it with `npm run test:e2e`.

A listed test shows that the behaviour is covered. It does not replace acceptance by RSwitch (`UAT_Signoff_Checklist.md`).

## Functional requirements

| Requirement | Subject | Tests |
|---|---|---|
| REQ-AUTH-001 | Password sign-in | `test_auth.py::test_unknown_email_is_indistinguishable`<br>`test_auth.py::test_mfa_not_enforced_gives_full_session` |
| REQ-AUTH-002 | Authenticator code | `test_auth.py::test_mfa_enforced_setup_token_is_restricted`<br>**E2E** |
| REQ-AUTH-003 | Lockout after 5 failures | `test_auth.py::test_lockout_after_five_failures`<br>`test_auth.py::test_mfa_failures_count_toward_lockout` |
| REQ-AUTH-004 | Password reset link | `test_auth.py::test_reset_token_single_use_and_expiry` |
| REQ-AUTH-005 | Inactivity timeout | `test_auth.py::test_idle_timeout_returns_401`<br>`test_auth.py::test_background_polling_is_not_activity` |
| REQ-AUTH-006 | Trusted device | `test_auth.py::test_trusted_device_skips_mfa` |
| REQ-AUTH-007 | Sign-ins recorded | `test_auth.py::test_inactive_account_is_logged` |
| REQ-AUTH-008 | Role-based access | `test_security.py::test_management_is_refused_by_every_write_endpoint`<br>`test_security.py::test_frontend_matrix_matches_backend`<br>`test_auth.py::test_rbac_403_message_never_names_module` |
| REQ-INTG-001 | Register of institutions | `test_integrations.py::test_participant_create_update_rules` |
| REQ-INTG-007 | Upload on behalf | `test_integrations.py::test_upload_only_to_manual_sources`<br>**E2E** |
| REQ-INTG-008 | Column checks, no partial load | `test_integrations.py::test_failed_validation_loads_nothing_and_notifies_compliance`<br>`test_integrations.py::test_csv_must_be_utf8` |
| REQ-INTG-011 | History keeps every attempt | `test_integrations.py::test_resubmission_chain_keeps_failed_attempt` |
| REQ-P360-001 | Institution profile | `test_participant360.py::test_profile_sections_and_no_data_exception`<br>`test_participant360.py::test_no_customer_level_data_in_participant_360` |
| REQ-P360-011 | Adjustable risk weights | `test_participant360.py::test_methodology_validation_and_permissions`<br>`test_participant360.py::test_changing_weights_recomputes_and_persists` |
| REQ-P360-012 | No score under 3 months | `test_participant360.py::test_insufficient_history_counts_from_first_submission` |
| REQ-COMP-001 | Compliance register | `test_compliance.py::test_document_requirement_review`<br>`test_compliance_controls.py::test_document_types_apply_by_institution_type` |
| REQ-COMP-002 | Register fields and frequency | `test_compliance.py::test_due_date_must_be_future_and_manage_is_compliance_only`<br>`test_compliance.py::test_next_due_date_per_frequency` |
| REQ-COMP-003 | Eight statuses | `test_compliance.py::test_full_lifecycle_with_illegal_transitions`<br>`test_compliance.py::test_overdue_rules` |
| REQ-COMP-004 | 90-day calendar | `test_compliance.py::test_dashboard_summary_and_report_rows_shape` |
| REQ-COMP-005 | Overdue and reminders | `test_compliance.py::test_deadline_reminders_to_compliance_and_participant_with_dedupe`<br>`test_compliance.py::test_overdue_escalates_to_senior_compliance` |
| REQ-COMP-006 | Record incidents | `test_compliance.py::test_incident_workflow_and_permissions` |
| REQ-COMP-007 | Incident statuses | `test_compliance.py::test_incident_workflow_and_permissions` |
| REQ-COMP-008 | Failure rate | `test_compliance.py::test_failure_and_adherence_rates_and_history` |
| REQ-COMP-009 | Full history | `test_compliance.py::test_failure_and_adherence_rates_and_history` |
| REQ-COMP-010 | Remediation actions | `test_compliance.py::test_incident_workflow_and_permissions` |
| REQ-COMP-011 | Escalate overdue remediation | `test_compliance.py::test_remediation_overdue_escalates_to_senior_compliance` |
| REQ-CTL-001 | Documents by institution type | `test_compliance_controls.py::test_document_types_apply_by_institution_type`<br>`test_compliance_controls.py::test_document_type_can_be_edited_by_compliance_only` |
| REQ-CTL-002 | Adjustable expiry window | `test_compliance_controls.py::test_expiry_window_follows_settings` |
| REQ-CTL-003 | Maker-checker | `test_compliance_controls.py::test_uploader_cannot_review_own_document`<br>`test_compliance_controls.py::test_uploader_cannot_review_own_return`<br>`test_compliance_controls.py::test_maker_checker_can_be_switched_off`<br>**E2E** |
| REQ-CTL-004 | Internal-only email | `test_compliance_controls.py::test_internal_only_keeps_email_inside_rdip`<br>**E2E** |
| REQ-CTL-005 | Content matches type | `test_compliance_controls.py::test_content_must_match_the_file_type` |
| REQ-CTL-006 | File checksum | `test_compliance_controls.py::test_checksum_and_safe_name_are_stored`<br>`test_compliance_controls.py::test_data_returns_are_checked_before_storage` |
| REQ-CTL-007 | Personal data checks | `test_compliance_controls.py::test_identity_and_card_numbers_are_blocked`<br>`test_compliance_controls.py::test_phone_numbers_are_flagged_for_the_reviewer`<br>`test_compliance_controls.py::test_personal_data_patterns`<br>`test_compliance_controls.py::test_hidden_personal_data_is_found`<br>`test_compliance_controls.py::test_pulled_data_with_personal_data_is_not_stored`<br>**E2E** |
| REQ-CTL-008 | Incident for expired critical document | `test_compliance_controls.py::test_expired_critical_document_opens_one_incident` |
| REQ-CTL-009 | Signed events | `test_compliance_controls.py::test_document_and_participant_events_are_queued`<br>`test_compliance_controls.py::test_delivery_is_signed_and_retried`<br>`test_compliance_controls.py::test_delivery_gives_up_after_the_last_retry` |
| REQ-CTL-010 | Tamper-evident audit | `test_security.py::test_events_are_linked_and_verify`<br>`test_security.py::test_edited_event_is_detected`<br>`test_security.py::test_deleted_event_is_detected`<br>**E2E** |
| REQ-CTL-011 | Scoped API keys | `test_security.py::test_scoped_key_reaches_only_its_own_endpoints`<br>`test_security.py::test_nobody_grants_a_key_more_than_their_own_role` |
| REQ-CTL-012 | Deferred modules off | `test_compliance_controls.py::test_extended_modules_are_off_by_default` |
| REQ-CTL-013 | Adjustable escalation | `test_compliance.py::test_escalation_waits_for_the_configured_number_of_days` |
| REQ-CTL-014 | Compliance dashboard | `test_dashboard.py::test_document_health_counts_match_the_documents_page`<br>`test_dashboard.py::test_document_health_follows_the_institution_filter`<br>`test_dashboard.py::test_pending_reviews_matches_the_queue_and_marks_own_uploads` |
| REQ-CTL-015 | Production start-up rules | `test_deployment.py::test_production_refuses_sample_or_shared_secrets`<br>`test_deployment.py::test_production_needs_a_password_for_the_first_administrator` |
| REQ-CTL-016 | Readiness check | `test_deployment.py::test_readiness_checks_the_database_and_the_file_store` |
| REQ-CTL-017 | Encrypted MFA secrets | `test_deployment.py::test_mfa_secret_is_encrypted_at_rest` |
| REQ-RPT-001 | Reports by role | `test_reports.py::test_generate_permission_matrix`<br>`test_reports.py::test_audit_pack_has_every_section_for_one_institution`<br>`test_reports.py::test_network_compliance_agrees_with_the_documents_page` |
| REQ-RPT-003 | PDF and Excel | `test_reports.py::test_every_format_is_produced_and_non_empty`<br>**E2E** |
| REQ-RPT-004 | Report history | `test_reports.py::test_history_lists_name_type_date_author_and_download_link` |
| REQ-RPT-005 | Scheduled reports | `test_reports.py::test_due_schedule_is_generated_once_and_emailed_to_requester_with_attachment` |
| REQ-NOTIF-001 | In-app notifications | `test_auth.py::test_notification_history_and_read_state` |
| REQ-NOTIF-003 | Switch events on or off | `test_auth.py::test_notification_event_toggle` |
| REQ-USR-001 | Invitations | `test_auth.py::test_invite_accept_and_expiry` |
| REQ-USR-003 | Deactivate, not delete | `test_auth.py::test_user_management_actions` |
| REQ-USR-006 | User actions audited | `test_auth.py::test_user_management_actions` |
| REQ-SET-002 | API key management | `test_auth.py::test_api_keys_create_masked_revoke` |
| REQ-SET-003 | Security settings | `test_auth.py::test_settings_validation_and_branding` |
| REQ-SET-004 | Reminder lead times | `test_compliance.py::test_deadline_reminders_to_compliance_and_participant_with_dedupe` |
| REQ-SET-005 | Audit export | `test_auth.py::test_audit_export_date_range` |

## Quality requirements

| Requirement (SRS section 8) | Evidence |
|---|---|
| Performance | `benchmarks/load_test.js`, results in `benchmarks/evaluation_report.md`; `test_performance.py` |
| Security | `backend/tests/test_security.py`; bandit and dependency audit in the evaluation report |
| Accessibility | `e2e/accessibility.spec.ts`; results in the evaluation report |
| Coverage | `pytest --cov`; result in the evaluation report |
| Recovery | Timed restore drill in the evaluation report |

## Not covered by an automated test

| Item | How it is checked |
|---|---|
| Overdue items shown in red (REQ-COMP-005) | UAT step 9 |
| TLS, firewall and hourly backups | Handover checklist, on the RSwitch server |
| Legal articles (SRS section 3) | Review by RSwitch's legal or compliance officer |

## Deferred requirements

REQ-GOV, REQ-AI, REQ-FIN, REQ-PIPE and REQ-MAP keep their tests (`test_governance.py`, `test_ai.py`, `test_inclusion.py`, `test_pipelines.py`), which run with the extended modules on. They are not part of Option 1 acceptance.
