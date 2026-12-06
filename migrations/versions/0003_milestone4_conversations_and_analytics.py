"""Milestone 4 tables: sales_interactions and sales_analytics.

Revision ID: 0003
Revises: 0002
"""
from alembic import op
import sqlalchemy as sa

revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'sales_interactions',
        sa.Column('interaction_id', sa.Integer(), primary_key=True),
        sa.Column('lead_id', sa.Integer(), sa.ForeignKey('leads.lead_id', ondelete='CASCADE'), nullable=False),
        sa.Column('interaction_type', sa.String(50), nullable=False, server_default='Call'),
        sa.Column('title', sa.String(200), nullable=False),
        sa.Column('raw_transcript', sa.Text(), nullable=False),
        sa.Column('executive_summary', sa.Text(), nullable=False),
        sa.Column('key_discussion_points', sa.JSON(), nullable=False),
        sa.Column('action_items', sa.JSON(), nullable=False),
        sa.Column('sentiment', sa.String(30), nullable=False, server_default='Positive'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_sales_interactions_lead_id', 'sales_interactions', ['lead_id'])
    op.create_index('ix_sales_interactions_created_at', 'sales_interactions', ['created_at'])

    op.create_table(
        'sales_analytics',
        sa.Column('analytics_id', sa.Integer(), primary_key=True),
        sa.Column('snapshot_label', sa.String(120), nullable=False, server_default='Pipeline Snapshot'),
        sa.Column('total_leads', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('active_leads', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('qualified_leads', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('converted_leads', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('conversion_rate', sa.Float(), nullable=False, server_default='0'),
        sa.Column('pipeline_value', sa.Float(), nullable=False, server_default='0'),
        sa.Column('weighted_pipeline_value', sa.Float(), nullable=False, server_default='0'),
        sa.Column('avg_response_time_hours', sa.Float(), nullable=False, server_default='0'),
        sa.Column('avg_sales_cycle_days', sa.Float(), nullable=False, server_default='0'),
        sa.Column('avg_lead_score', sa.Float(), nullable=False, server_default='0'),
        sa.Column('avg_conversion_probability', sa.Float(), nullable=False, server_default='0'),
        sa.Column('stage_breakdown', sa.JSON(), nullable=False),
        sa.Column('industry_breakdown', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_sales_analytics_created_at', 'sales_analytics', ['created_at'])


def downgrade():
    op.drop_table('sales_analytics')
    op.drop_table('sales_interactions')
