"""initial schema: 23 tables (BRD data model + bank_review status)

Revision ID: 0001
Revises:
Create Date: 2026-12-15
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table('audit_log',
    sa.Column('actor_id', sa.UUID(), nullable=True),
    sa.Column('action', sa.String(length=40), nullable=False),
    sa.Column('entity', sa.String(length=60), nullable=False),
    sa.Column('entity_id', sa.UUID(), nullable=True),
    sa.Column('before', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('after', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('ip', sa.String(length=45), nullable=True),
    sa.Column('at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_audit_log'))
    )
    op.create_index(op.f('ix_audit_log_action'), 'audit_log', ['action'], unique=False)
    op.create_index(op.f('ix_audit_log_actor_id'), 'audit_log', ['actor_id'], unique=False)
    op.create_index(op.f('ix_audit_log_at'), 'audit_log', ['at'], unique=False)
    op.create_index(op.f('ix_audit_log_entity'), 'audit_log', ['entity'], unique=False)
    op.create_table('bank_branch',
    sa.Column('bank_name', sa.String(length=150), nullable=False),
    sa.Column('branch_name', sa.String(length=150), nullable=False),
    sa.Column('ifsc', sa.String(length=11), nullable=False),
    sa.Column('gp_ids', postgresql.ARRAY(sa.UUID()), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_bank_branch')),
    sa.UniqueConstraint('ifsc', name=op.f('uq_bank_branch_ifsc'))
    )
    op.create_table('business_template',
    sa.Column('code', sa.String(length=50), nullable=False),
    sa.Column('category', sa.Enum('food_processing', 'livestock', 'agri_allied', 'manufacturing', 'textiles', 'services', name='template_category', native_enum=False, create_constraint=True, length=30), nullable=False),
    sa.Column('name_en', sa.String(length=150), nullable=False),
    sa.Column('name_mr', sa.String(length=150), nullable=False),
    sa.Column('description_en', sa.Text(), nullable=True),
    sa.Column('description_mr', sa.Text(), nullable=True),
    sa.Column('image_url', sa.String(length=300), nullable=True),
    sa.Column('difficulty', sa.Enum('easy', 'medium', 'hard', name='difficulty', native_enum=False, create_constraint=True, length=30), nullable=False),
    sa.Column('defaults', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('licences', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('risks', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('market_tips_mr', sa.Text(), nullable=True),
    sa.Column('market_tips_en', sa.Text(), nullable=True),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('version', sa.Integer(), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_business_template')),
    sa.UniqueConstraint('code', name=op.f('uq_business_template_code'))
    )
    op.create_index(op.f('ix_business_template_category'), 'business_template', ['category'], unique=False)
    op.create_table('district',
    sa.Column('name_en', sa.String(length=100), nullable=False),
    sa.Column('name_mr', sa.String(length=100), nullable=False),
    sa.Column('code', sa.String(length=20), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_district')),
    sa.UniqueConstraint('code', name=op.f('uq_district_code'))
    )
    op.create_table('otp_request',
    sa.Column('mobile_hash', sa.String(length=64), nullable=False),
    sa.Column('otp_hash', sa.String(length=128), nullable=False),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('attempts', sa.Integer(), nullable=False),
    sa.Column('used_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('locked_until', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_otp_request'))
    )
    op.create_index(op.f('ix_otp_request_mobile_hash'), 'otp_request', ['mobile_hash'], unique=False)
    op.create_table('scheme',
    sa.Column('code', sa.String(length=50), nullable=False),
    sa.Column('name_en', sa.String(length=200), nullable=False),
    sa.Column('name_mr', sa.String(length=200), nullable=False),
    sa.Column('description_en', sa.Text(), nullable=True),
    sa.Column('description_mr', sa.Text(), nullable=True),
    sa.Column('official_url', sa.String(length=300), nullable=True),
    sa.Column('rules', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('subsidy_pct', sa.Numeric(precision=5, scale=2), nullable=False),
    sa.Column('subsidy_cap', sa.BigInteger(), nullable=True),
    sa.Column('own_contribution_pct', sa.Numeric(precision=5, scale=2), nullable=False),
    sa.Column('documents', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_scheme')),
    sa.UniqueConstraint('code', name=op.f('uq_scheme_code'))
    )
    op.create_table('setting',
    sa.Column('key', sa.String(length=100), nullable=False),
    sa.Column('value', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_setting')),
    sa.UniqueConstraint('key', name=op.f('uq_setting_key'))
    )
    op.create_table('user',
    sa.Column('mobile', sa.Text(), nullable=False),
    sa.Column('mobile_hash', sa.String(length=64), nullable=False),
    sa.Column('name', sa.String(length=150), nullable=False),
    sa.Column('role', sa.Enum('shg_member', 'shg_leader', 'crp', 'bank_officer', 'gp_officer', 'block_officer', 'admin', name='user_role', native_enum=False, create_constraint=True, length=30), nullable=False),
    sa.Column('language', sa.Enum('mr', 'en', name='language', native_enum=False, create_constraint=True, length=30), nullable=False),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('last_login_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('consent_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('token_version', sa.Integer(), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_user'))
    )
    op.create_index(op.f('ix_user_mobile_hash'), 'user', ['mobile_hash'], unique=True)
    op.create_index(op.f('ix_user_role'), 'user', ['role'], unique=False)
    op.create_table('notification',
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('type', sa.String(length=40), nullable=False),
    sa.Column('title_mr', sa.String(length=300), nullable=False),
    sa.Column('title_en', sa.String(length=300), nullable=False),
    sa.Column('link', sa.String(length=300), nullable=True),
    sa.Column('read_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], name=op.f('fk_notification_user_id_user')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_notification'))
    )
    op.create_index(op.f('ix_notification_user_id'), 'notification', ['user_id'], unique=False)
    op.create_table('taluka',
    sa.Column('district_id', sa.UUID(), nullable=False),
    sa.Column('name_en', sa.String(length=100), nullable=False),
    sa.Column('name_mr', sa.String(length=100), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['district_id'], ['district.id'], name=op.f('fk_taluka_district_id_district')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_taluka'))
    )
    op.create_index(op.f('ix_taluka_district_id'), 'taluka', ['district_id'], unique=False)
    op.create_table('user_scope',
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('scope_type', sa.Enum('shg', 'gp', 'taluka', 'district', 'branch', name='scope_type', native_enum=False, create_constraint=True, length=30), nullable=False),
    sa.Column('scope_id', sa.UUID(), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], name=op.f('fk_user_scope_user_id_user')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_user_scope'))
    )
    op.create_index(op.f('ix_user_scope_scope_id'), 'user_scope', ['scope_id'], unique=False)
    op.create_index(op.f('ix_user_scope_user_id'), 'user_scope', ['user_id'], unique=False)
    op.create_table('gram_panchayat',
    sa.Column('taluka_id', sa.UUID(), nullable=False),
    sa.Column('name_en', sa.String(length=100), nullable=False),
    sa.Column('name_mr', sa.String(length=100), nullable=False),
    sa.Column('lgd_code', sa.String(length=20), nullable=True),
    sa.Column('code', sa.String(length=10), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['taluka_id'], ['taluka.id'], name=op.f('fk_gram_panchayat_taluka_id_taluka')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_gram_panchayat')),
    sa.UniqueConstraint('code', name=op.f('uq_gram_panchayat_code')),
    sa.UniqueConstraint('lgd_code', name=op.f('uq_gram_panchayat_lgd_code'))
    )
    op.create_index(op.f('ix_gram_panchayat_taluka_id'), 'gram_panchayat', ['taluka_id'], unique=False)
    op.create_table('shg',
    sa.Column('gp_id', sa.UUID(), nullable=False),
    sa.Column('name', sa.String(length=200), nullable=False),
    sa.Column('village', sa.String(length=150), nullable=False),
    sa.Column('formation_date', sa.Date(), nullable=True),
    sa.Column('vo_name', sa.String(length=200), nullable=True),
    sa.Column('clf_name', sa.String(length=200), nullable=True),
    sa.Column('bank_account', sa.Text(), nullable=True),
    sa.Column('bank_account_masked', sa.String(length=30), nullable=True),
    sa.Column('total_savings', sa.BigInteger(), nullable=False),
    sa.Column('existing_loan_outstanding', sa.BigInteger(), nullable=False),
    sa.Column('repayment_status', sa.String(length=30), nullable=True),
    sa.Column('umed_code', sa.String(length=50), nullable=True),
    sa.Column('assigned_crp_id', sa.UUID(), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['assigned_crp_id'], ['user.id'], name=op.f('fk_shg_assigned_crp_id_user')),
    sa.ForeignKeyConstraint(['gp_id'], ['gram_panchayat.id'], name=op.f('fk_shg_gp_id_gram_panchayat')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_shg'))
    )
    op.create_index(op.f('ix_shg_assigned_crp_id'), 'shg', ['assigned_crp_id'], unique=False)
    op.create_index(op.f('ix_shg_gp_id'), 'shg', ['gp_id'], unique=False)
    op.create_index(op.f('ix_shg_name'), 'shg', ['name'], unique=False)
    op.create_table('support_ticket',
    sa.Column('raised_by', sa.UUID(), nullable=False),
    sa.Column('gp_id', sa.UUID(), nullable=True),
    sa.Column('subject', sa.String(length=200), nullable=False),
    sa.Column('body', sa.Text(), nullable=False),
    sa.Column('status', sa.Enum('open', 'in_progress', 'resolved', 'closed', name='ticket_status', native_enum=False, create_constraint=True, length=30), nullable=False),
    sa.Column('first_response_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('resolved_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['gp_id'], ['gram_panchayat.id'], name=op.f('fk_support_ticket_gp_id_gram_panchayat')),
    sa.ForeignKeyConstraint(['raised_by'], ['user.id'], name=op.f('fk_support_ticket_raised_by_user')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_support_ticket'))
    )
    op.create_table('business_plan',
    sa.Column('plan_no', sa.String(length=40), nullable=False),
    sa.Column('shg_id', sa.UUID(), nullable=False),
    sa.Column('template_id', sa.UUID(), nullable=True),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('status', sa.Enum('draft', 'submitted', 'returned', 'crp_approved', 'sent_to_bank', 'bank_review', 'bank_query', 'sanctioned', 'rejected', 'disbursed', 'active', 'closed', name='plan_status', native_enum=False, create_constraint=True, length=30), nullable=False),
    sa.Column('current_version_id', sa.UUID(), nullable=True),
    sa.Column('viability', sa.Enum('green', 'yellow', 'red', name='viability', native_enum=False, create_constraint=True, length=30), nullable=True),
    sa.Column('assigned_crp_id', sa.UUID(), nullable=True),
    sa.Column('bank_branch_id', sa.UUID(), nullable=True),
    sa.Column('total_project_cost', sa.BigInteger(), nullable=True),
    sa.Column('avg_monthly_profit', sa.BigInteger(), nullable=True),
    sa.Column('loan_amount', sa.BigInteger(), nullable=True),
    sa.Column('sanctioned_amount', sa.BigInteger(), nullable=True),
    sa.Column('sanctioned_on', sa.Date(), nullable=True),
    sa.Column('disbursed_amount', sa.BigInteger(), nullable=True),
    sa.Column('disbursed_on', sa.Date(), nullable=True),
    sa.Column('submitted_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['assigned_crp_id'], ['user.id'], name=op.f('fk_business_plan_assigned_crp_id_user')),
    sa.ForeignKeyConstraint(['bank_branch_id'], ['bank_branch.id'], name=op.f('fk_business_plan_bank_branch_id_bank_branch')),
    sa.ForeignKeyConstraint(['shg_id'], ['shg.id'], name=op.f('fk_business_plan_shg_id_shg')),
    sa.ForeignKeyConstraint(['template_id'], ['business_template.id'], name=op.f('fk_business_plan_template_id_business_template')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_business_plan')),
    sa.UniqueConstraint('plan_no', name=op.f('uq_business_plan_plan_no'))
    )
    op.create_index(op.f('ix_business_plan_assigned_crp_id'), 'business_plan', ['assigned_crp_id'], unique=False)
    op.create_index(op.f('ix_business_plan_bank_branch_id'), 'business_plan', ['bank_branch_id'], unique=False)
    op.create_index(op.f('ix_business_plan_shg_id'), 'business_plan', ['shg_id'], unique=False)
    op.create_index(op.f('ix_business_plan_status'), 'business_plan', ['status'], unique=False)
    op.create_index(op.f('ix_business_plan_viability'), 'business_plan', ['viability'], unique=False)
    op.create_table('shg_member',
    sa.Column('shg_id', sa.UUID(), nullable=False),
    sa.Column('user_id', sa.UUID(), nullable=True),
    sa.Column('name', sa.String(length=150), nullable=False),
    sa.Column('age', sa.Integer(), nullable=True),
    sa.Column('mobile', sa.Text(), nullable=True),
    sa.Column('education', sa.String(length=100), nullable=True),
    sa.Column('skills', postgresql.ARRAY(sa.Text()), nullable=False),
    sa.Column('experience', sa.Text(), nullable=True),
    sa.Column('role_in_shg', sa.String(length=30), nullable=True),
    sa.Column('consent_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('consent_by', sa.UUID(), nullable=True),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['consent_by'], ['user.id'], name=op.f('fk_shg_member_consent_by_user')),
    sa.ForeignKeyConstraint(['shg_id'], ['shg.id'], name=op.f('fk_shg_member_shg_id_shg')),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], name=op.f('fk_shg_member_user_id_user')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_shg_member'))
    )
    op.create_index(op.f('ix_shg_member_shg_id'), 'shg_member', ['shg_id'], unique=False)
    op.create_table('actual_entry',
    sa.Column('plan_id', sa.UUID(), nullable=False),
    sa.Column('month', sa.String(length=7), nullable=False),
    sa.Column('units_produced', sa.Integer(), nullable=False),
    sa.Column('revenue', sa.BigInteger(), nullable=False),
    sa.Column('expenses', sa.BigInteger(), nullable=False),
    sa.Column('member_incomes', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('entered_by', sa.UUID(), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['entered_by'], ['user.id'], name=op.f('fk_actual_entry_entered_by_user')),
    sa.ForeignKeyConstraint(['plan_id'], ['business_plan.id'], name=op.f('fk_actual_entry_plan_id_business_plan')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_actual_entry')),
    sa.UniqueConstraint('plan_id', 'month', name=op.f('uq_actual_entry_plan_id'))
    )
    op.create_index(op.f('ix_actual_entry_plan_id'), 'actual_entry', ['plan_id'], unique=False)
    op.create_table('plan_member',
    sa.Column('plan_id', sa.UUID(), nullable=False),
    sa.Column('shg_member_id', sa.UUID(), nullable=False),
    sa.Column('role_in_business', sa.String(length=100), nullable=True),
    sa.Column('monthly_wage', sa.BigInteger(), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['plan_id'], ['business_plan.id'], name=op.f('fk_plan_member_plan_id_business_plan')),
    sa.ForeignKeyConstraint(['shg_member_id'], ['shg_member.id'], name=op.f('fk_plan_member_shg_member_id_shg_member')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_plan_member')),
    sa.UniqueConstraint('plan_id', 'shg_member_id', name=op.f('uq_plan_member_plan_id'))
    )
    op.create_index(op.f('ix_plan_member_plan_id'), 'plan_member', ['plan_id'], unique=False)
    op.create_table('plan_scheme',
    sa.Column('plan_id', sa.UUID(), nullable=False),
    sa.Column('scheme_id', sa.UUID(), nullable=False),
    sa.Column('match_result', sa.Enum('eligible', 'maybe', 'not_eligible', name='match_result', native_enum=False, create_constraint=True, length=30), nullable=False),
    sa.Column('reasons', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('applied', sa.Boolean(), nullable=False),
    sa.Column('subsidy_amount', sa.BigInteger(), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['plan_id'], ['business_plan.id'], name=op.f('fk_plan_scheme_plan_id_business_plan')),
    sa.ForeignKeyConstraint(['scheme_id'], ['scheme.id'], name=op.f('fk_plan_scheme_scheme_id_scheme')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_plan_scheme')),
    sa.UniqueConstraint('plan_id', 'scheme_id', name=op.f('uq_plan_scheme_plan_id'))
    )
    op.create_index(op.f('ix_plan_scheme_plan_id'), 'plan_scheme', ['plan_id'], unique=False)
    op.create_table('plan_status_event',
    sa.Column('plan_id', sa.UUID(), nullable=False),
    sa.Column('from_status', sa.Enum('draft', 'submitted', 'returned', 'crp_approved', 'sent_to_bank', 'bank_review', 'bank_query', 'sanctioned', 'rejected', 'disbursed', 'active', 'closed', name='from_status', native_enum=False, create_constraint=True, length=30), nullable=True),
    sa.Column('to_status', sa.Enum('draft', 'submitted', 'returned', 'crp_approved', 'sent_to_bank', 'bank_review', 'bank_query', 'sanctioned', 'rejected', 'disbursed', 'active', 'closed', name='to_status', native_enum=False, create_constraint=True, length=30), nullable=False),
    sa.Column('actor_id', sa.UUID(), nullable=False),
    sa.Column('remark', sa.Text(), nullable=True),
    sa.Column('sanctioned_amount', sa.BigInteger(), nullable=True),
    sa.Column('event_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['actor_id'], ['user.id'], name=op.f('fk_plan_status_event_actor_id_user')),
    sa.ForeignKeyConstraint(['plan_id'], ['business_plan.id'], name=op.f('fk_plan_status_event_plan_id_business_plan')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_plan_status_event'))
    )
    op.create_index(op.f('ix_plan_status_event_plan_id'), 'plan_status_event', ['plan_id'], unique=False)
    op.create_table('plan_version',
    sa.Column('plan_id', sa.UUID(), nullable=False),
    sa.Column('version_no', sa.Integer(), nullable=False),
    sa.Column('data', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('results', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('viability_reasons', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('locked', sa.Boolean(), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['plan_id'], ['business_plan.id'], name=op.f('fk_plan_version_plan_id_business_plan')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_plan_version')),
    sa.UniqueConstraint('plan_id', 'version_no', name=op.f('uq_plan_version_plan_id'))
    )
    op.create_index(op.f('ix_plan_version_plan_id'), 'plan_version', ['plan_id'], unique=False)
    op.create_table('plan_comment',
    sa.Column('plan_id', sa.UUID(), nullable=False),
    sa.Column('version_id', sa.UUID(), nullable=False),
    sa.Column('step_key', sa.String(length=40), nullable=True),
    sa.Column('author_id', sa.UUID(), nullable=False),
    sa.Column('body', sa.Text(), nullable=False),
    sa.Column('resolved', sa.Boolean(), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['author_id'], ['user.id'], name=op.f('fk_plan_comment_author_id_user')),
    sa.ForeignKeyConstraint(['plan_id'], ['business_plan.id'], name=op.f('fk_plan_comment_plan_id_business_plan')),
    sa.ForeignKeyConstraint(['version_id'], ['plan_version.id'], name=op.f('fk_plan_comment_version_id_plan_version')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_plan_comment'))
    )
    op.create_index(op.f('ix_plan_comment_plan_id'), 'plan_comment', ['plan_id'], unique=False)
    op.create_table('plan_document',
    sa.Column('plan_id', sa.UUID(), nullable=False),
    sa.Column('version_id', sa.UUID(), nullable=False),
    sa.Column('language', sa.Enum('mr', 'en', name='language', native_enum=False, create_constraint=True, length=30), nullable=False),
    sa.Column('kind', sa.String(length=20), nullable=False),
    sa.Column('file_path', sa.String(length=300), nullable=False),
    sa.Column('generated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['plan_id'], ['business_plan.id'], name=op.f('fk_plan_document_plan_id_business_plan')),
    sa.ForeignKeyConstraint(['version_id'], ['plan_version.id'], name=op.f('fk_plan_document_version_id_plan_version')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_plan_document'))
    )
    op.create_index(op.f('ix_plan_document_plan_id'), 'plan_document', ['plan_id'], unique=False)
    op.create_foreign_key(op.f('fk_business_plan_current_version_id_plan_version'), 'business_plan', 'plan_version', ['current_version_id'], ['id'])
    # ### end Alembic commands ###


def downgrade() -> None:
    op.drop_constraint(op.f('fk_business_plan_current_version_id_plan_version'), 'business_plan', type_='foreignkey')
    op.drop_table('plan_document')
    op.drop_table('plan_comment')
    op.drop_table('plan_version')
    op.drop_table('plan_status_event')
    op.drop_table('plan_scheme')
    op.drop_table('plan_member')
    op.drop_table('actual_entry')
    op.drop_table('shg_member')
    op.drop_table('business_plan')
    op.drop_table('support_ticket')
    op.drop_table('shg')
    op.drop_table('gram_panchayat')
    op.drop_table('user_scope')
    op.drop_table('taluka')
    op.drop_table('notification')
    op.drop_table('user')
    op.drop_table('setting')
    op.drop_table('scheme')
    op.drop_table('otp_request')
    op.drop_table('district')
    op.drop_table('business_template')
    op.drop_table('bank_branch')
    op.drop_table('audit_log')
    # ### end Alembic commands ###
