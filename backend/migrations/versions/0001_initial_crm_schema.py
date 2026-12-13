"""initial CRM schema

Revision ID: 0001
Revises: 
"""
from alembic import op
import sqlalchemy as sa


revision = '0001'
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    # Reviewed initial schema; independent of future ORM changes.
    op.create_table('leads',
    sa.Column('name', sa.String(length=150), nullable=False),
    sa.Column('phone', sa.String(length=16), nullable=False),
    sa.Column('email', sa.String(length=254), nullable=True),
    sa.Column('budget', sa.Numeric(precision=14, scale=2), nullable=True),
    sa.Column('property_type', sa.String(length=100), nullable=False),
    sa.Column('preferred_location', sa.String(length=200), nullable=False),
    sa.Column('bedrooms', sa.Integer(), nullable=True),
    sa.Column('source', sa.String(length=100), nullable=True),
    sa.Column('status', sa.Enum('New', 'Contacted', 'Interested', 'Converted', 'Lost', name='lead_status', native_enum=False, create_constraint=True), server_default='New', nullable=False),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
    sa.CheckConstraint('bedrooms IS NULL OR bedrooms >= 0', name=op.f('ck_leads_nonnegative_bedrooms')),
    sa.CheckConstraint('budget IS NULL OR budget > 0', name=op.f('ck_leads_positive_budget')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_leads'))
    )
    with op.batch_alter_table('leads', schema=None) as batch_op:
        batch_op.create_index('ix_leads_created_at', ['created_at'], unique=False)
        batch_op.create_index('ix_leads_name', ['name'], unique=False)
        batch_op.create_index('ix_leads_phone', ['phone'], unique=False)
        batch_op.create_index('ix_leads_preferred_location', ['preferred_location'], unique=False)
        batch_op.create_index('ix_leads_status', ['status'], unique=False)

    op.create_table('followups',
    sa.Column('lead_id', sa.Uuid(), nullable=False),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('due_date', sa.DateTime(timezone=True), nullable=False),
    sa.Column('status', sa.Enum('Pending', 'Completed', 'Cancelled', name='followup_status', native_enum=False, create_constraint=True), server_default='Pending', nullable=False),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
    sa.ForeignKeyConstraint(['lead_id'], ['leads.id'], name=op.f('fk_followups_lead_id_leads'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_followups'))
    )
    with op.batch_alter_table('followups', schema=None) as batch_op:
        batch_op.create_index('ix_followups_lead_id', ['lead_id'], unique=False)
        batch_op.create_index('ix_followups_status_due_date', ['status', 'due_date'], unique=False)

    op.create_table('site_visits',
    sa.Column('lead_id', sa.Uuid(), nullable=False),
    sa.Column('property_name', sa.String(length=200), nullable=False),
    sa.Column('property_location', sa.String(length=200), nullable=False),
    sa.Column('visit_date', sa.Date(), nullable=False),
    sa.Column('visit_time', sa.Time(), nullable=False),
    sa.Column('status', sa.Enum('Scheduled', 'Completed', 'Cancelled', 'Rescheduled', name='visit_status', native_enum=False, create_constraint=True), server_default='Scheduled', nullable=False),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
    sa.ForeignKeyConstraint(['lead_id'], ['leads.id'], name=op.f('fk_site_visits_lead_id_leads'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_site_visits'))
    )
    with op.batch_alter_table('site_visits', schema=None) as batch_op:
        batch_op.create_index('ix_site_visits_lead_id', ['lead_id'], unique=False)
        batch_op.create_index('ix_site_visits_status_visit_date_visit_time', ['status', 'visit_date', 'visit_time'], unique=False)
        batch_op.create_index('ix_site_visits_visit_date', ['visit_date'], unique=False)


def downgrade():
    # Reviewed initial schema; independent of future ORM changes.
    with op.batch_alter_table('site_visits', schema=None) as batch_op:
        batch_op.drop_index('ix_site_visits_visit_date')
        batch_op.drop_index('ix_site_visits_status_visit_date_visit_time')
        batch_op.drop_index('ix_site_visits_lead_id')

    op.drop_table('site_visits')
    with op.batch_alter_table('followups', schema=None) as batch_op:
        batch_op.drop_index('ix_followups_status_due_date')
        batch_op.drop_index('ix_followups_lead_id')

    op.drop_table('followups')
    with op.batch_alter_table('leads', schema=None) as batch_op:
        batch_op.drop_index('ix_leads_status')
        batch_op.drop_index('ix_leads_preferred_location')
        batch_op.drop_index('ix_leads_phone')
        batch_op.drop_index('ix_leads_name')
        batch_op.drop_index('ix_leads_created_at')

    op.drop_table('leads')
