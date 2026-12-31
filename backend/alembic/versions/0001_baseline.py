"""baseline"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = '0001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('auditevent',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('timestamp', sa.DateTime(), nullable=False),
    sa.Column('actor_email', sa.String(), nullable=False),
    sa.Column('actor_name', sa.String(), nullable=False),
    sa.Column('actor_role', sa.String(), nullable=False),
    sa.Column('action', sa.String(), nullable=False),
    sa.Column('resource', sa.String(), nullable=False),
    sa.Column('ip_address', sa.String(), nullable=False),
    sa.Column('user_agent', sa.String(), nullable=False),
    sa.Column('status', sa.String(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_auditevent_timestamp'), 'auditevent', ['timestamp'], unique=False)
    op.create_table('emailoutbox',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('to_address', sa.String(), nullable=False),
    sa.Column('subject', sa.String(), nullable=False),
    sa.Column('body', sa.String(), nullable=False),
    sa.Column('event', sa.String(), nullable=False),
    sa.Column('dedupe_key', sa.String(), nullable=False),
    sa.Column('attachments', sa.JSON(), nullable=True),
    sa.Column('status', sa.String(), nullable=False),
    sa.Column('error', sa.String(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_emailoutbox_created_at'), 'emailoutbox', ['created_at'], unique=False)
    op.create_index(op.f('ix_emailoutbox_dedupe_key'), 'emailoutbox', ['dedupe_key'], unique=False)
    op.create_index(op.f('ix_emailoutbox_to_address'), 'emailoutbox', ['to_address'], unique=False)
    op.create_table('participant',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(), nullable=False),
    sa.Column('short_name', sa.String(), nullable=False),
    sa.Column('code', sa.String(), nullable=False),
    sa.Column('type', sa.String(), nullable=False),
    sa.Column('country', sa.String(), nullable=False),
    sa.Column('region', sa.String(), nullable=False),
    sa.Column('registration_date', sa.Date(), nullable=True),
    sa.Column('primary_contact_name', sa.String(), nullable=False),
    sa.Column('primary_contact_email', sa.String(), nullable=False),
    sa.Column('status', sa.String(), nullable=False),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('expected_frequency_days', sa.Integer(), nullable=False),
    sa.Column('risk_score', sa.Float(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_participant_code'), 'participant', ['code'], unique=True)
    op.create_table('requireddocumenttype',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(), nullable=False),
    sa.Column('renewal_months', sa.Integer(), nullable=True),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('name')
    )
    op.create_table('systemsetting',
    sa.Column('key', sa.String(), nullable=False),
    sa.Column('value', sa.JSON(), nullable=True),
    sa.PrimaryKeyConstraint('key')
    )
    op.create_table('workinggroup',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(), nullable=False),
    sa.Column('chair', sa.String(), nullable=False),
    sa.Column('members', sa.String(), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('name')
    )
    op.create_table('ingestiontemplate',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('participant_id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(), nullable=False),
    sa.Column('version', sa.Integer(), nullable=False),
    sa.Column('applies_to', sa.String(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['participant_id'], ['participant.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_ingestiontemplate_participant_id'), 'ingestiontemplate', ['participant_id'], unique=False)
    op.create_table('participantnote',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('participant_id', sa.Integer(), nullable=False),
    sa.Column('author', sa.String(), nullable=False),
    sa.Column('note', sa.String(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['participant_id'], ['participant.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_participantnote_participant_id'), 'participantnote', ['participant_id'], unique=False)
    op.create_table('participantriskscore',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('participant_id', sa.Integer(), nullable=False),
    sa.Column('run_id', sa.String(), nullable=False),
    sa.Column('trigger', sa.String(), nullable=False),
    sa.Column('computed_at', sa.DateTime(), nullable=False),
    sa.Column('status', sa.String(), nullable=False),
    sa.Column('composite', sa.Float(), nullable=True),
    sa.Column('band', sa.String(), nullable=True),
    sa.Column('compliance_score', sa.Float(), nullable=True),
    sa.Column('operational_score', sa.Float(), nullable=True),
    sa.Column('technical_score', sa.Float(), nullable=True),
    sa.Column('months_of_history', sa.Float(), nullable=False),
    sa.Column('first_submission_at', sa.DateTime(), nullable=True),
    sa.Column('config_hash', sa.String(), nullable=False),
    sa.Column('breakdown', sa.JSON(), nullable=True),
    sa.ForeignKeyConstraint(['participant_id'], ['participant.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_participantriskscore_computed_at'), 'participantriskscore', ['computed_at'], unique=False)
    op.create_index(op.f('ix_participantriskscore_participant_id'), 'participantriskscore', ['participant_id'], unique=False)
    op.create_index(op.f('ix_participantriskscore_run_id'), 'participantriskscore', ['run_id'], unique=False)
    op.create_table('user',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('email', sa.String(), nullable=False),
    sa.Column('full_name', sa.String(), nullable=False),
    sa.Column('hashed_password', sa.String(), nullable=False),
    sa.Column('role', sa.Enum('compliance', 'business', 'board', 'technical', 'participant', name='userrole'), nullable=False),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('is_senior', sa.Boolean(), nullable=False),
    sa.Column('participant_id', sa.Integer(), nullable=True),
    sa.Column('mfa_secret', sa.String(), nullable=True),
    sa.Column('mfa_enabled', sa.Boolean(), nullable=False),
    sa.Column('recovery_codes', sa.JSON(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_login_at', sa.DateTime(), nullable=True),
    sa.Column('failed_attempts', sa.Integer(), nullable=False),
    sa.Column('locked_until', sa.DateTime(), nullable=True),
    sa.Column('password_history', sa.JSON(), nullable=True),
    sa.Column('password_changed_at', sa.DateTime(), nullable=True),
    sa.Column('pending_invite', sa.Boolean(), nullable=False),
    sa.Column('invited_at', sa.DateTime(), nullable=True),
    sa.Column('invited_by', sa.String(), nullable=False),
    sa.ForeignKeyConstraint(['participant_id'], ['participant.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_user_email'), 'user', ['email'], unique=True)
    op.create_table('anomalyalert',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('participant_id', sa.Integer(), nullable=False),
    sa.Column('dedupe_key', sa.String(), nullable=False),
    sa.Column('signal_key', sa.String(), nullable=False),
    sa.Column('evidence_keys', sa.JSON(), nullable=True),
    sa.Column('indicator_code', sa.String(), nullable=False),
    sa.Column('indicator', sa.String(), nullable=False),
    sa.Column('baseline_value', sa.String(), nullable=False),
    sa.Column('observed_value', sa.String(), nullable=False),
    sa.Column('deviation', sa.String(), nullable=False),
    sa.Column('deviation_pct', sa.Float(), nullable=True),
    sa.Column('recommended_area', sa.String(), nullable=False),
    sa.Column('severity', sa.String(), nullable=False),
    sa.Column('baseline_method', sa.String(), nullable=False),
    sa.Column('baseline_method_key', sa.String(), nullable=False),
    sa.Column('methodology', sa.String(), nullable=False),
    sa.Column('data_sources', sa.JSON(), nullable=True),
    sa.Column('detector', sa.String(), nullable=False),
    sa.Column('source_submission_ids', sa.JSON(), nullable=True),
    sa.Column('status', sa.String(), nullable=False),
    sa.Column('assignee_id', sa.Integer(), nullable=True),
    sa.Column('assignee_name', sa.String(), nullable=False),
    sa.Column('recurrence_of', sa.Integer(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('status_changed_at', sa.DateTime(), nullable=False),
    sa.Column('last_detected_at', sa.DateTime(), nullable=False),
    sa.Column('resolved_at', sa.DateTime(), nullable=True),
    sa.Column('closed_at', sa.DateTime(), nullable=True),
    sa.Column('notes', sa.JSON(), nullable=True),
    sa.Column('resolution_summary', sa.String(), nullable=False),
    sa.ForeignKeyConstraint(['assignee_id'], ['user.id'], ),
    sa.ForeignKeyConstraint(['participant_id'], ['participant.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('dedupe_key')
    )
    op.create_index(op.f('ix_anomalyalert_participant_id'), 'anomalyalert', ['participant_id'], unique=False)
    op.create_index(op.f('ix_anomalyalert_signal_key'), 'anomalyalert', ['signal_key'], unique=False)
    op.create_table('apikey',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(), nullable=False),
    sa.Column('prefix', sa.String(), nullable=False),
    sa.Column('key_hash', sa.String(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_used_at', sa.DateTime(), nullable=True),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_apikey_key_hash'), 'apikey', ['key_hash'], unique=False)
    op.create_table('compliancerequirement',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('participant_id', sa.Integer(), nullable=False),
    sa.Column('requirement_name', sa.String(), nullable=False),
    sa.Column('regulatory_reference', sa.String(), nullable=False),
    sa.Column('kind', sa.String(), nullable=False),
    sa.Column('template_id', sa.Integer(), nullable=True),
    sa.Column('doc_type_id', sa.Integer(), nullable=True),
    sa.Column('frequency', sa.String(), nullable=False),
    sa.Column('anchor_day', sa.Integer(), nullable=True),
    sa.Column('description', sa.String(), nullable=False),
    sa.Column('due_date', sa.Date(), nullable=False),
    sa.Column('submission_status', sa.String(), nullable=False),
    sa.Column('submitted_at', sa.DateTime(), nullable=True),
    sa.Column('reviewed_by', sa.String(), nullable=False),
    sa.Column('reviewed_by_id', sa.Integer(), nullable=True),
    sa.Column('approved_at', sa.DateTime(), nullable=True),
    sa.Column('rejection_reason', sa.String(), nullable=False),
    sa.Column('active', sa.Boolean(), nullable=False),
    sa.Column('created_by', sa.String(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_by', sa.String(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['doc_type_id'], ['requireddocumenttype.id'], ),
    sa.ForeignKeyConstraint(['participant_id'], ['participant.id'], ),
    sa.ForeignKeyConstraint(['reviewed_by_id'], ['user.id'], ),
    sa.ForeignKeyConstraint(['template_id'], ['ingestiontemplate.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_compliancerequirement_participant_id'), 'compliancerequirement', ['participant_id'], unique=False)
    op.create_table('fieldmapping',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('code', sa.String(), nullable=False),
    sa.Column('name', sa.String(), nullable=False),
    sa.Column('source_system', sa.String(), nullable=False),
    sa.Column('participant_id', sa.Integer(), nullable=True),
    sa.Column('source_template_id', sa.Integer(), nullable=True),
    sa.Column('target_standard', sa.String(), nullable=False),
    sa.Column('active_version_id', sa.Integer(), nullable=True),
    sa.Column('cloned_from_id', sa.Integer(), nullable=True),
    sa.Column('created_by', sa.String(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['participant_id'], ['participant.id'], ),
    sa.ForeignKeyConstraint(['source_template_id'], ['ingestiontemplate.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_fieldmapping_code'), 'fieldmapping', ['code'], unique=True)
    op.create_index(op.f('ix_fieldmapping_participant_id'), 'fieldmapping', ['participant_id'], unique=False)
    op.create_table('governancecommittee',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(), nullable=False),
    sa.Column('type', sa.String(), nullable=False),
    sa.Column('description', sa.String(), nullable=False),
    sa.Column('chair_id', sa.Integer(), nullable=True),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['chair_id'], ['user.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_governancecommittee_name'), 'governancecommittee', ['name'], unique=True)
    op.create_table('issue',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('participant_id', sa.Integer(), nullable=False),
    sa.Column('incident_date', sa.Date(), nullable=True),
    sa.Column('description', sa.String(), nullable=False),
    sa.Column('severity', sa.Enum('critical', 'high', 'medium', 'low', name='issueseverity'), nullable=False),
    sa.Column('status', sa.Enum('open', 'under_investigation', 'remediation_in_progress', 'resolved', 'closed', name='issuestatus'), nullable=False),
    sa.Column('raised_by_id', sa.Integer(), nullable=True),
    sa.Column('owner_id', sa.Integer(), nullable=True),
    sa.Column('assignee', sa.String(), nullable=False),
    sa.Column('acknowledged_at', sa.DateTime(), nullable=True),
    sa.Column('resolved_at', sa.DateTime(), nullable=True),
    sa.Column('closed_at', sa.DateTime(), nullable=True),
    sa.Column('resolution_summary', sa.String(), nullable=False),
    sa.Column('due_date', sa.Date(), nullable=True),
    sa.Column('notes', sa.String(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['owner_id'], ['user.id'], ),
    sa.ForeignKeyConstraint(['participant_id'], ['participant.id'], ),
    sa.ForeignKeyConstraint(['raised_by_id'], ['user.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_issue_owner_id'), 'issue', ['owner_id'], unique=False)
    op.create_index(op.f('ix_issue_participant_id'), 'issue', ['participant_id'], unique=False)
    op.create_table('notification',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('dedupe_key', sa.String(), nullable=False),
    sa.Column('event', sa.String(), nullable=False),
    sa.Column('title', sa.String(), nullable=False),
    sa.Column('message', sa.String(), nullable=False),
    sa.Column('severity', sa.String(), nullable=False),
    sa.Column('link', sa.String(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('read', sa.Boolean(), nullable=False),
    sa.Column('dismissed', sa.Boolean(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_notification_dedupe_key'), 'notification', ['dedupe_key'], unique=False)
    op.create_index(op.f('ix_notification_user_id'), 'notification', ['user_id'], unique=False)
    op.create_table('reportrun',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('report', sa.String(), nullable=False),
    sa.Column('name', sa.String(), nullable=False),
    sa.Column('format', sa.String(), nullable=False),
    sa.Column('filters', sa.JSON(), nullable=True),
    sa.Column('participant_id', sa.Integer(), nullable=True),
    sa.Column('date_from', sa.String(), nullable=True),
    sa.Column('date_to', sa.String(), nullable=True),
    sa.Column('status', sa.String(), nullable=False),
    sa.Column('error', sa.String(), nullable=False),
    sa.Column('row_count', sa.Integer(), nullable=True),
    sa.Column('storage_key', sa.String(), nullable=False),
    sa.Column('filename', sa.String(), nullable=False),
    sa.Column('size_bytes', sa.Integer(), nullable=False),
    sa.Column('generated_by', sa.String(), nullable=False),
    sa.Column('generated_by_id', sa.Integer(), nullable=True),
    sa.Column('generated_at', sa.DateTime(), nullable=False),
    sa.Column('finished_at', sa.DateTime(), nullable=True),
    sa.Column('schedule_id', sa.Integer(), nullable=True),
    sa.Column('dedupe_key', sa.String(), nullable=False),
    sa.ForeignKeyConstraint(['generated_by_id'], ['user.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_reportrun_dedupe_key'), 'reportrun', ['dedupe_key'], unique=False)
    op.create_index(op.f('ix_reportrun_generated_at'), 'reportrun', ['generated_at'], unique=False)
    op.create_index(op.f('ix_reportrun_generated_by_id'), 'reportrun', ['generated_by_id'], unique=False)
    op.create_index(op.f('ix_reportrun_report'), 'reportrun', ['report'], unique=False)
    op.create_index(op.f('ix_reportrun_schedule_id'), 'reportrun', ['schedule_id'], unique=False)
    op.create_table('reportschedule',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(), nullable=False),
    sa.Column('report', sa.String(), nullable=False),
    sa.Column('format', sa.String(), nullable=False),
    sa.Column('frequency', sa.String(), nullable=False),
    sa.Column('filters', sa.JSON(), nullable=True),
    sa.Column('recipient', sa.String(), nullable=False),
    sa.Column('active', sa.Boolean(), nullable=False),
    sa.Column('created_by', sa.String(), nullable=False),
    sa.Column('created_by_id', sa.Integer(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('start_at', sa.DateTime(), nullable=True),
    sa.Column('next_run_at', sa.DateTime(), nullable=True),
    sa.Column('last_run_at', sa.DateTime(), nullable=True),
    sa.Column('last_run_id', sa.Integer(), nullable=True),
    sa.Column('cancelled_at', sa.DateTime(), nullable=True),
    sa.Column('cancelled_by', sa.String(), nullable=False),
    sa.ForeignKeyConstraint(['created_by_id'], ['user.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_reportschedule_created_by_id'), 'reportschedule', ['created_by_id'], unique=False)
    op.create_table('reporttemplate',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(), nullable=False),
    sa.Column('report', sa.String(), nullable=False),
    sa.Column('filters', sa.JSON(), nullable=True),
    sa.Column('format', sa.String(), nullable=False),
    sa.Column('owner_id', sa.Integer(), nullable=False),
    sa.Column('owner_name', sa.String(), nullable=False),
    sa.Column('shared', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['owner_id'], ['user.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_reporttemplate_owner_id'), 'reporttemplate', ['owner_id'], unique=False)
    op.create_index(op.f('ix_reporttemplate_report'), 'reporttemplate', ['report'], unique=False)
    op.create_table('templatecolumn',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('template_id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(), nullable=False),
    sa.Column('type', sa.String(), nullable=False),
    sa.Column('rule', sa.String(), nullable=False),
    sa.Column('required', sa.Boolean(), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['template_id'], ['ingestiontemplate.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_templatecolumn_template_id'), 'templatecolumn', ['template_id'], unique=False)
    op.create_table('trusteddevice',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('token_hash', sa.String(), nullable=False),
    sa.Column('user_agent', sa.String(), nullable=False),
    sa.Column('ip_address', sa.String(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('expires_at', sa.DateTime(), nullable=False),
    sa.Column('last_used_at', sa.DateTime(), nullable=True),
    sa.Column('revoked_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_trusteddevice_token_hash'), 'trusteddevice', ['token_hash'], unique=False)
    op.create_index(op.f('ix_trusteddevice_user_id'), 'trusteddevice', ['user_id'], unique=False)
    op.create_table('usersession',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('jti', sa.String(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('scope', sa.String(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_activity_at', sa.DateTime(), nullable=False),
    sa.Column('expires_at', sa.DateTime(), nullable=True),
    sa.Column('revoked_at', sa.DateTime(), nullable=True),
    sa.Column('revoked_reason', sa.String(), nullable=False),
    sa.Column('ip_address', sa.String(), nullable=False),
    sa.Column('user_agent', sa.String(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_usersession_jti'), 'usersession', ['jti'], unique=True)
    op.create_index(op.f('ix_usersession_user_id'), 'usersession', ['user_id'], unique=False)
    op.create_table('usertoken',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('purpose', sa.String(), nullable=False),
    sa.Column('token_hash', sa.String(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('created_by', sa.String(), nullable=False),
    sa.Column('expires_at', sa.DateTime(), nullable=False),
    sa.Column('used_at', sa.DateTime(), nullable=True),
    sa.Column('revoked_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_usertoken_purpose'), 'usertoken', ['purpose'], unique=False)
    op.create_index(op.f('ix_usertoken_token_hash'), 'usertoken', ['token_hash'], unique=True)
    op.create_index(op.f('ix_usertoken_user_id'), 'usertoken', ['user_id'], unique=False)
    op.create_table('committeemember',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('committee_id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=True),
    sa.Column('participant_id', sa.Integer(), nullable=True),
    sa.Column('name', sa.String(), nullable=False),
    sa.Column('email', sa.String(), nullable=False),
    sa.Column('role', sa.String(), nullable=False),
    sa.Column('joined_on', sa.Date(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['committee_id'], ['governancecommittee.id'], ),
    sa.ForeignKeyConstraint(['participant_id'], ['participant.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_committeemember_committee_id'), 'committeemember', ['committee_id'], unique=False)
    op.create_index(op.f('ix_committeemember_user_id'), 'committeemember', ['user_id'], unique=False)
    op.create_table('compliancecycle',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('requirement_id', sa.Integer(), nullable=False),
    sa.Column('period', sa.String(), nullable=False),
    sa.Column('due_date', sa.Date(), nullable=False),
    sa.Column('stage', sa.String(), nullable=False),
    sa.Column('status', sa.String(), nullable=False),
    sa.Column('submitted_at', sa.DateTime(), nullable=True),
    sa.Column('reviewed_by', sa.String(), nullable=False),
    sa.Column('reviewed_by_id', sa.Integer(), nullable=True),
    sa.Column('reviewed_at', sa.DateTime(), nullable=True),
    sa.Column('approved_at', sa.DateTime(), nullable=True),
    sa.Column('approved_submission_id', sa.Integer(), nullable=True),
    sa.Column('approved_document_id', sa.Integer(), nullable=True),
    sa.Column('on_time', sa.Boolean(), nullable=True),
    sa.Column('rejection_reason', sa.String(), nullable=False),
    sa.Column('correction_requested_at', sa.DateTime(), nullable=True),
    sa.Column('correction_requested_by', sa.String(), nullable=False),
    sa.Column('correction_note', sa.String(), nullable=False),
    sa.Column('overdue_at', sa.DateTime(), nullable=True),
    sa.Column('opened_at', sa.DateTime(), nullable=False),
    sa.Column('closed_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['requirement_id'], ['compliancerequirement.id'], ),
    sa.ForeignKeyConstraint(['reviewed_by_id'], ['user.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_compliancecycle_requirement_id'), 'compliancecycle', ['requirement_id'], unique=False)
    op.create_table('compliancedocument',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('participant_id', sa.Integer(), nullable=False),
    sa.Column('doc_type_id', sa.Integer(), nullable=False),
    sa.Column('filename', sa.String(), nullable=False),
    sa.Column('storage_key', sa.String(), nullable=False),
    sa.Column('uploaded_at', sa.DateTime(), nullable=False),
    sa.Column('expiry_date', sa.Date(), nullable=True),
    sa.Column('notes', sa.String(), nullable=False),
    sa.Column('uploaded_by', sa.String(), nullable=False),
    sa.Column('requirement_id', sa.Integer(), nullable=True),
    sa.Column('review_status', sa.String(), nullable=False),
    sa.Column('review_note', sa.String(), nullable=False),
    sa.Column('rejection_reason', sa.String(), nullable=False),
    sa.Column('reviewed_by', sa.String(), nullable=False),
    sa.Column('reviewed_by_id', sa.Integer(), nullable=True),
    sa.Column('reviewed_at', sa.DateTime(), nullable=True),
    sa.Column('replaces_document_id', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['doc_type_id'], ['requireddocumenttype.id'], ),
    sa.ForeignKeyConstraint(['participant_id'], ['participant.id'], ),
    sa.ForeignKeyConstraint(['requirement_id'], ['compliancerequirement.id'], ),
    sa.ForeignKeyConstraint(['reviewed_by_id'], ['user.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_compliancedocument_doc_type_id'), 'compliancedocument', ['doc_type_id'], unique=False)
    op.create_index(op.f('ix_compliancedocument_participant_id'), 'compliancedocument', ['participant_id'], unique=False)
    op.create_index(op.f('ix_compliancedocument_requirement_id'), 'compliancedocument', ['requirement_id'], unique=False)
    op.create_table('govdocument',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('title', sa.String(), nullable=False),
    sa.Column('category', sa.String(), nullable=False),
    sa.Column('committee', sa.String(), nullable=False),
    sa.Column('committee_id', sa.Integer(), nullable=True),
    sa.Column('version', sa.String(), nullable=False),
    sa.Column('access_level', sa.String(), nullable=False),
    sa.Column('filename', sa.String(), nullable=False),
    sa.Column('storage_key', sa.String(), nullable=False),
    sa.Column('content_type', sa.String(), nullable=False),
    sa.Column('size_bytes', sa.Integer(), nullable=False),
    sa.Column('uploaded_by', sa.String(), nullable=False),
    sa.Column('uploaded_by_id', sa.Integer(), nullable=True),
    sa.Column('uploaded_at', sa.DateTime(), nullable=False),
    sa.Column('meeting_id', sa.Integer(), nullable=True),
    sa.Column('series_id', sa.Integer(), nullable=True),
    sa.Column('is_latest', sa.Boolean(), nullable=False),
    sa.ForeignKeyConstraint(['committee_id'], ['governancecommittee.id'], ),
    sa.ForeignKeyConstraint(['uploaded_by_id'], ['user.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_govdocument_committee_id'), 'govdocument', ['committee_id'], unique=False)
    op.create_index(op.f('ix_govdocument_meeting_id'), 'govdocument', ['meeting_id'], unique=False)
    op.create_index(op.f('ix_govdocument_series_id'), 'govdocument', ['series_id'], unique=False)
    op.create_table('integration',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('participant_id', sa.Integer(), nullable=False),
    sa.Column('source_name', sa.String(), nullable=False),
    sa.Column('integration_mode', sa.String(), nullable=False),
    sa.Column('endpoint_url_encrypted', sa.String(), nullable=False),
    sa.Column('auth_type', sa.String(), nullable=False),
    sa.Column('credentials_encrypted', sa.String(), nullable=False),
    sa.Column('schedule_cron', sa.String(), nullable=False),
    sa.Column('template_id', sa.Integer(), nullable=True),
    sa.Column('mapping_id', sa.Integer(), nullable=True),
    sa.Column('status', sa.Enum('healthy', 'warning', 'failed', 'pending', 'not_configured', 'running', 'queued', 'paused', name='integrationstatus'), nullable=False),
    sa.Column('paused', sa.Boolean(), nullable=False),
    sa.Column('note', sa.String(), nullable=False),
    sa.Column('source', sa.Enum('manual', 'schedule_check', 'pipeline', name='integrationsource'), nullable=False),
    sa.Column('warnings', sa.JSON(), nullable=True),
    sa.Column('last_sync_at', sa.DateTime(), nullable=True),
    sa.Column('last_sync_records', sa.Integer(), nullable=False),
    sa.Column('last_sync_errors', sa.Integer(), nullable=False),
    sa.Column('last_submission_at', sa.DateTime(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('created_by', sa.String(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.Column('updated_by', sa.String(), nullable=False),
    sa.ForeignKeyConstraint(['mapping_id'], ['fieldmapping.id'], ),
    sa.ForeignKeyConstraint(['participant_id'], ['participant.id'], ),
    sa.ForeignKeyConstraint(['template_id'], ['ingestiontemplate.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_integration_participant_id'), 'integration', ['participant_id'], unique=False)
    op.create_table('mappingversion',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('mapping_id', sa.Integer(), nullable=False),
    sa.Column('is_draft', sa.Boolean(), nullable=False),
    sa.Column('number', sa.Integer(), nullable=False),
    sa.Column('notes', sa.String(), nullable=False),
    sa.Column('mapped_count', sa.Integer(), nullable=False),
    sa.Column('total_count', sa.Integer(), nullable=False),
    sa.Column('published_by', sa.String(), nullable=False),
    sa.Column('published_at', sa.DateTime(), nullable=True),
    sa.Column('created_by', sa.String(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['mapping_id'], ['fieldmapping.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mappingversion_mapping_id'), 'mappingversion', ['mapping_id'], unique=False)
    op.create_table('remediationaction',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('incident_id', sa.Integer(), nullable=False),
    sa.Column('description', sa.String(), nullable=False),
    sa.Column('owner_id', sa.Integer(), nullable=False),
    sa.Column('due_date', sa.Date(), nullable=False),
    sa.Column('status', sa.String(), nullable=False),
    sa.Column('completed_at', sa.DateTime(), nullable=True),
    sa.Column('completed_by', sa.String(), nullable=False),
    sa.Column('completion_note', sa.String(), nullable=False),
    sa.Column('created_by', sa.String(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['incident_id'], ['issue.id'], ),
    sa.ForeignKeyConstraint(['owner_id'], ['user.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_remediationaction_incident_id'), 'remediationaction', ['incident_id'], unique=False)
    op.create_index(op.f('ix_remediationaction_owner_id'), 'remediationaction', ['owner_id'], unique=False)
    op.create_table('fieldrule',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('mapping_id', sa.Integer(), nullable=False),
    sa.Column('version_id', sa.Integer(), nullable=False),
    sa.Column('source_field', sa.String(), nullable=False),
    sa.Column('target_field', sa.String(), nullable=False),
    sa.Column('transform', sa.String(), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['mapping_id'], ['fieldmapping.id'], ),
    sa.ForeignKeyConstraint(['version_id'], ['mappingversion.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_fieldrule_mapping_id'), 'fieldrule', ['mapping_id'], unique=False)
    op.create_index(op.f('ix_fieldrule_version_id'), 'fieldrule', ['version_id'], unique=False)
    op.create_table('integrationstatuschange',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('integration_id', sa.Integer(), nullable=False),
    sa.Column('participant_id', sa.Integer(), nullable=False),
    sa.Column('status', sa.String(), nullable=False),
    sa.Column('at', sa.DateTime(), nullable=False),
    sa.Column('source', sa.String(), nullable=False),
    sa.Column('note', sa.String(), nullable=False),
    sa.ForeignKeyConstraint(['integration_id'], ['integration.id'], ),
    sa.ForeignKeyConstraint(['participant_id'], ['participant.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_integrationstatuschange_at'), 'integrationstatuschange', ['at'], unique=False)
    op.create_index(op.f('ix_integrationstatuschange_integration_id'), 'integrationstatuschange', ['integration_id'], unique=False)
    op.create_index(op.f('ix_integrationstatuschange_participant_id'), 'integrationstatuschange', ['participant_id'], unique=False)
    op.create_table('meeting',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('title', sa.String(), nullable=False),
    sa.Column('committee', sa.String(), nullable=False),
    sa.Column('committee_id', sa.Integer(), nullable=True),
    sa.Column('scheduled_at', sa.DateTime(), nullable=False),
    sa.Column('duration_minutes', sa.Integer(), nullable=False),
    sa.Column('location', sa.String(), nullable=False),
    sa.Column('agenda', sa.String(), nullable=False),
    sa.Column('decisions', sa.JSON(), nullable=True),
    sa.Column('attendees_count', sa.Integer(), nullable=False),
    sa.Column('decisions_count', sa.Integer(), nullable=False),
    sa.Column('minutes_document_id', sa.Integer(), nullable=True),
    sa.Column('created_by', sa.String(), nullable=False),
    sa.Column('created_by_id', sa.Integer(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['committee_id'], ['governancecommittee.id'], ),
    sa.ForeignKeyConstraint(['created_by_id'], ['user.id'], ),
    sa.ForeignKeyConstraint(['minutes_document_id'], ['govdocument.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_meeting_committee_id'), 'meeting', ['committee_id'], unique=False)
    op.create_table('pipelineconfig',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(), nullable=False),
    sa.Column('integration_id', sa.Integer(), nullable=False),
    sa.Column('schedule_cron', sa.String(), nullable=False),
    sa.Column('mapping_id', sa.Integer(), nullable=True),
    sa.Column('active', sa.Boolean(), nullable=False),
    sa.Column('is_default', sa.Boolean(), nullable=False),
    sa.Column('next_run_at', sa.DateTime(), nullable=True),
    sa.Column('last_enqueued_at', sa.DateTime(), nullable=True),
    sa.Column('created_by', sa.String(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['integration_id'], ['integration.id'], ),
    sa.ForeignKeyConstraint(['mapping_id'], ['fieldmapping.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_pipelineconfig_integration_id'), 'pipelineconfig', ['integration_id'], unique=False)
    op.create_table('submission',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('participant_id', sa.Integer(), nullable=False),
    sa.Column('integration_id', sa.Integer(), nullable=True),
    sa.Column('template_id', sa.Integer(), nullable=True),
    sa.Column('period', sa.String(), nullable=False),
    sa.Column('filename', sa.String(), nullable=False),
    sa.Column('storage_key', sa.String(), nullable=False),
    sa.Column('uploaded_at', sa.DateTime(), nullable=False),
    sa.Column('uploaded_by', sa.String(), nullable=False),
    sa.Column('result', sa.Enum('passed', 'failed', name='submissionresult'), nullable=False),
    sa.Column('error_count', sa.Integer(), nullable=False),
    sa.Column('errors', sa.JSON(), nullable=True),
    sa.Column('warning_count', sa.Integer(), nullable=False),
    sa.Column('warnings', sa.JSON(), nullable=True),
    sa.Column('records_received', sa.Integer(), nullable=False),
    sa.Column('row_count', sa.Integer(), nullable=False),
    sa.Column('numeric_totals', sa.JSON(), nullable=True),
    sa.Column('breakdowns', sa.JSON(), nullable=True),
    sa.Column('loaded_at', sa.DateTime(), nullable=True),
    sa.Column('review_status', sa.String(), nullable=False),
    sa.Column('review_note', sa.String(), nullable=False),
    sa.Column('reviewed_by', sa.String(), nullable=False),
    sa.Column('reviewed_at', sa.DateTime(), nullable=True),
    sa.Column('requirement_id', sa.Integer(), nullable=True),
    sa.Column('status', sa.String(), nullable=False),
    sa.Column('rejection_reason', sa.String(), nullable=False),
    sa.Column('replaces_submission_id', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['integration_id'], ['integration.id'], ),
    sa.ForeignKeyConstraint(['participant_id'], ['participant.id'], ),
    sa.ForeignKeyConstraint(['requirement_id'], ['compliancerequirement.id'], ),
    sa.ForeignKeyConstraint(['template_id'], ['ingestiontemplate.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_submission_integration_id'), 'submission', ['integration_id'], unique=False)
    op.create_index(op.f('ix_submission_participant_id'), 'submission', ['participant_id'], unique=False)
    op.create_index(op.f('ix_submission_requirement_id'), 'submission', ['requirement_id'], unique=False)
    op.create_table('actionitem',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('description', sa.String(), nullable=False),
    sa.Column('owner', sa.String(), nullable=False),
    sa.Column('owner_user_id', sa.Integer(), nullable=True),
    sa.Column('owner_participant_id', sa.Integer(), nullable=True),
    sa.Column('committee', sa.String(), nullable=False),
    sa.Column('committee_id', sa.Integer(), nullable=True),
    sa.Column('meeting_id', sa.Integer(), nullable=True),
    sa.Column('due_date', sa.Date(), nullable=False),
    sa.Column('status', sa.String(), nullable=False),
    sa.Column('completed', sa.Boolean(), nullable=False),
    sa.Column('started_at', sa.DateTime(), nullable=True),
    sa.Column('completed_at', sa.DateTime(), nullable=True),
    sa.Column('completed_by', sa.String(), nullable=False),
    sa.Column('created_by', sa.String(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['committee_id'], ['governancecommittee.id'], ),
    sa.ForeignKeyConstraint(['meeting_id'], ['meeting.id'], ),
    sa.ForeignKeyConstraint(['owner_participant_id'], ['participant.id'], ),
    sa.ForeignKeyConstraint(['owner_user_id'], ['user.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_actionitem_committee_id'), 'actionitem', ['committee_id'], unique=False)
    op.create_index(op.f('ix_actionitem_meeting_id'), 'actionitem', ['meeting_id'], unique=False)
    op.create_index(op.f('ix_actionitem_owner_user_id'), 'actionitem', ['owner_user_id'], unique=False)
    op.create_table('compliancecycleitem',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('cycle_id', sa.Integer(), nullable=False),
    sa.Column('submission_id', sa.Integer(), nullable=True),
    sa.Column('document_id', sa.Integer(), nullable=True),
    sa.Column('linked_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['cycle_id'], ['compliancecycle.id'], ),
    sa.ForeignKeyConstraint(['document_id'], ['compliancedocument.id'], ),
    sa.ForeignKeyConstraint(['submission_id'], ['submission.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('document_id'),
    sa.UniqueConstraint('submission_id')
    )
    op.create_index(op.f('ix_compliancecycleitem_cycle_id'), 'compliancecycleitem', ['cycle_id'], unique=False)
    op.create_table('meetingattendee',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('meeting_id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=True),
    sa.Column('member_id', sa.Integer(), nullable=True),
    sa.Column('name', sa.String(), nullable=False),
    sa.Column('email', sa.String(), nullable=False),
    sa.ForeignKeyConstraint(['meeting_id'], ['meeting.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_meetingattendee_meeting_id'), 'meetingattendee', ['meeting_id'], unique=False)
    op.create_index(op.f('ix_meetingattendee_member_id'), 'meetingattendee', ['member_id'], unique=False)
    op.create_table('pipelinejob',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(), nullable=False),
    sa.Column('participant_id', sa.Integer(), nullable=False),
    sa.Column('integration_id', sa.Integer(), nullable=True),
    sa.Column('config_id', sa.Integer(), nullable=True),
    sa.Column('submission_id', sa.Integer(), nullable=True),
    sa.Column('trigger', sa.String(), nullable=False),
    sa.Column('triggered_by', sa.String(), nullable=False),
    sa.Column('status', sa.String(), nullable=False),
    sa.Column('progress', sa.Integer(), nullable=False),
    sa.Column('current_step', sa.String(), nullable=False),
    sa.Column('queued_at', sa.DateTime(), nullable=False),
    sa.Column('started_at', sa.DateTime(), nullable=True),
    sa.Column('finished_at', sa.DateTime(), nullable=True),
    sa.Column('heartbeat_at', sa.DateTime(), nullable=True),
    sa.Column('records_processed', sa.Integer(), nullable=False),
    sa.Column('error_count', sa.Integer(), nullable=False),
    sa.Column('warning_count', sa.Integer(), nullable=False),
    sa.Column('mapping_id', sa.Integer(), nullable=True),
    sa.Column('mapping_version_id', sa.Integer(), nullable=True),
    sa.Column('mapping_label', sa.String(), nullable=False),
    sa.Column('stop_requested', sa.Boolean(), nullable=False),
    sa.Column('stopped_by', sa.String(), nullable=False),
    sa.Column('reprocess_of_id', sa.Integer(), nullable=True),
    sa.Column('summary', sa.String(), nullable=False),
    sa.ForeignKeyConstraint(['config_id'], ['pipelineconfig.id'], ),
    sa.ForeignKeyConstraint(['integration_id'], ['integration.id'], ),
    sa.ForeignKeyConstraint(['participant_id'], ['participant.id'], ),
    sa.ForeignKeyConstraint(['submission_id'], ['submission.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_pipelinejob_integration_id'), 'pipelinejob', ['integration_id'], unique=False)
    op.create_index(op.f('ix_pipelinejob_participant_id'), 'pipelinejob', ['participant_id'], unique=False)
    op.create_index(op.f('ix_pipelinejob_queued_at'), 'pipelinejob', ['queued_at'], unique=False)
    op.create_index(op.f('ix_pipelinejob_status'), 'pipelinejob', ['status'], unique=False)
    op.create_index(op.f('ix_pipelinejob_submission_id'), 'pipelinejob', ['submission_id'], unique=False)
    op.create_table('pipelinelog',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('job_id', sa.Integer(), nullable=False),
    sa.Column('at', sa.DateTime(), nullable=False),
    sa.Column('step', sa.String(), nullable=False),
    sa.Column('level', sa.String(), nullable=False),
    sa.Column('message', sa.String(), nullable=False),
    sa.ForeignKeyConstraint(['job_id'], ['pipelinejob.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_pipelinelog_at'), 'pipelinelog', ['at'], unique=False)
    op.create_index(op.f('ix_pipelinelog_job_id'), 'pipelinelog', ['job_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_pipelinelog_job_id'), table_name='pipelinelog')
    op.drop_index(op.f('ix_pipelinelog_at'), table_name='pipelinelog')
    op.drop_table('pipelinelog')
    op.drop_index(op.f('ix_pipelinejob_submission_id'), table_name='pipelinejob')
    op.drop_index(op.f('ix_pipelinejob_status'), table_name='pipelinejob')
    op.drop_index(op.f('ix_pipelinejob_queued_at'), table_name='pipelinejob')
    op.drop_index(op.f('ix_pipelinejob_participant_id'), table_name='pipelinejob')
    op.drop_index(op.f('ix_pipelinejob_integration_id'), table_name='pipelinejob')
    op.drop_table('pipelinejob')
    op.drop_index(op.f('ix_meetingattendee_member_id'), table_name='meetingattendee')
    op.drop_index(op.f('ix_meetingattendee_meeting_id'), table_name='meetingattendee')
    op.drop_table('meetingattendee')
    op.drop_index(op.f('ix_compliancecycleitem_cycle_id'), table_name='compliancecycleitem')
    op.drop_table('compliancecycleitem')
    op.drop_index(op.f('ix_actionitem_owner_user_id'), table_name='actionitem')
    op.drop_index(op.f('ix_actionitem_meeting_id'), table_name='actionitem')
    op.drop_index(op.f('ix_actionitem_committee_id'), table_name='actionitem')
    op.drop_table('actionitem')
    op.drop_index(op.f('ix_submission_requirement_id'), table_name='submission')
    op.drop_index(op.f('ix_submission_participant_id'), table_name='submission')
    op.drop_index(op.f('ix_submission_integration_id'), table_name='submission')
    op.drop_table('submission')
    op.drop_index(op.f('ix_pipelineconfig_integration_id'), table_name='pipelineconfig')
    op.drop_table('pipelineconfig')
    op.drop_index(op.f('ix_meeting_committee_id'), table_name='meeting')
    op.drop_table('meeting')
    op.drop_index(op.f('ix_integrationstatuschange_participant_id'), table_name='integrationstatuschange')
    op.drop_index(op.f('ix_integrationstatuschange_integration_id'), table_name='integrationstatuschange')
    op.drop_index(op.f('ix_integrationstatuschange_at'), table_name='integrationstatuschange')
    op.drop_table('integrationstatuschange')
    op.drop_index(op.f('ix_fieldrule_version_id'), table_name='fieldrule')
    op.drop_index(op.f('ix_fieldrule_mapping_id'), table_name='fieldrule')
    op.drop_table('fieldrule')
    op.drop_index(op.f('ix_remediationaction_owner_id'), table_name='remediationaction')
    op.drop_index(op.f('ix_remediationaction_incident_id'), table_name='remediationaction')
    op.drop_table('remediationaction')
    op.drop_index(op.f('ix_mappingversion_mapping_id'), table_name='mappingversion')
    op.drop_table('mappingversion')
    op.drop_index(op.f('ix_integration_participant_id'), table_name='integration')
    op.drop_table('integration')
    op.drop_index(op.f('ix_govdocument_series_id'), table_name='govdocument')
    op.drop_index(op.f('ix_govdocument_meeting_id'), table_name='govdocument')
    op.drop_index(op.f('ix_govdocument_committee_id'), table_name='govdocument')
    op.drop_table('govdocument')
    op.drop_index(op.f('ix_compliancedocument_requirement_id'), table_name='compliancedocument')
    op.drop_index(op.f('ix_compliancedocument_participant_id'), table_name='compliancedocument')
    op.drop_index(op.f('ix_compliancedocument_doc_type_id'), table_name='compliancedocument')
    op.drop_table('compliancedocument')
    op.drop_index(op.f('ix_compliancecycle_requirement_id'), table_name='compliancecycle')
    op.drop_table('compliancecycle')
    op.drop_index(op.f('ix_committeemember_user_id'), table_name='committeemember')
    op.drop_index(op.f('ix_committeemember_committee_id'), table_name='committeemember')
    op.drop_table('committeemember')
    op.drop_index(op.f('ix_usertoken_user_id'), table_name='usertoken')
    op.drop_index(op.f('ix_usertoken_token_hash'), table_name='usertoken')
    op.drop_index(op.f('ix_usertoken_purpose'), table_name='usertoken')
    op.drop_table('usertoken')
    op.drop_index(op.f('ix_usersession_user_id'), table_name='usersession')
    op.drop_index(op.f('ix_usersession_jti'), table_name='usersession')
    op.drop_table('usersession')
    op.drop_index(op.f('ix_trusteddevice_user_id'), table_name='trusteddevice')
    op.drop_index(op.f('ix_trusteddevice_token_hash'), table_name='trusteddevice')
    op.drop_table('trusteddevice')
    op.drop_index(op.f('ix_templatecolumn_template_id'), table_name='templatecolumn')
    op.drop_table('templatecolumn')
    op.drop_index(op.f('ix_reporttemplate_report'), table_name='reporttemplate')
    op.drop_index(op.f('ix_reporttemplate_owner_id'), table_name='reporttemplate')
    op.drop_table('reporttemplate')
    op.drop_index(op.f('ix_reportschedule_created_by_id'), table_name='reportschedule')
    op.drop_table('reportschedule')
    op.drop_index(op.f('ix_reportrun_schedule_id'), table_name='reportrun')
    op.drop_index(op.f('ix_reportrun_report'), table_name='reportrun')
    op.drop_index(op.f('ix_reportrun_generated_by_id'), table_name='reportrun')
    op.drop_index(op.f('ix_reportrun_generated_at'), table_name='reportrun')
    op.drop_index(op.f('ix_reportrun_dedupe_key'), table_name='reportrun')
    op.drop_table('reportrun')
    op.drop_index(op.f('ix_notification_user_id'), table_name='notification')
    op.drop_index(op.f('ix_notification_dedupe_key'), table_name='notification')
    op.drop_table('notification')
    op.drop_index(op.f('ix_issue_participant_id'), table_name='issue')
    op.drop_index(op.f('ix_issue_owner_id'), table_name='issue')
    op.drop_table('issue')
    op.drop_index(op.f('ix_governancecommittee_name'), table_name='governancecommittee')
    op.drop_table('governancecommittee')
    op.drop_index(op.f('ix_fieldmapping_participant_id'), table_name='fieldmapping')
    op.drop_index(op.f('ix_fieldmapping_code'), table_name='fieldmapping')
    op.drop_table('fieldmapping')
    op.drop_index(op.f('ix_compliancerequirement_participant_id'), table_name='compliancerequirement')
    op.drop_table('compliancerequirement')
    op.drop_index(op.f('ix_apikey_key_hash'), table_name='apikey')
    op.drop_table('apikey')
    op.drop_index(op.f('ix_anomalyalert_signal_key'), table_name='anomalyalert')
    op.drop_index(op.f('ix_anomalyalert_participant_id'), table_name='anomalyalert')
    op.drop_table('anomalyalert')
    op.drop_index(op.f('ix_user_email'), table_name='user')
    op.drop_table('user')
    op.drop_index(op.f('ix_participantriskscore_run_id'), table_name='participantriskscore')
    op.drop_index(op.f('ix_participantriskscore_participant_id'), table_name='participantriskscore')
    op.drop_index(op.f('ix_participantriskscore_computed_at'), table_name='participantriskscore')
    op.drop_table('participantriskscore')
    op.drop_index(op.f('ix_participantnote_participant_id'), table_name='participantnote')
    op.drop_table('participantnote')
    op.drop_index(op.f('ix_ingestiontemplate_participant_id'), table_name='ingestiontemplate')
    op.drop_table('ingestiontemplate')
    op.drop_table('workinggroup')
    op.drop_table('systemsetting')
    op.drop_table('requireddocumenttype')
    op.drop_index(op.f('ix_participant_code'), table_name='participant')
    op.drop_table('participant')
    op.drop_index(op.f('ix_emailoutbox_to_address'), table_name='emailoutbox')
    op.drop_index(op.f('ix_emailoutbox_dedupe_key'), table_name='emailoutbox')
    op.drop_index(op.f('ix_emailoutbox_created_at'), table_name='emailoutbox')
    op.drop_table('emailoutbox')
    op.drop_index(op.f('ix_auditevent_timestamp'), table_name='auditevent')
    op.drop_table('auditevent')
    if op.get_bind().dialect.name == "postgresql":
        for name in ("userrole", "issueseverity", "issuestatus", "integrationstatus", "integrationsource", "submissionresult"):
            sa.Enum(name=name).drop(op.get_bind(), checkfirst=True)
