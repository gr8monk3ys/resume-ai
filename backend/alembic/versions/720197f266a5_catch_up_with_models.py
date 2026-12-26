"""Catch up with the models: billing, interview prep, email and onboarding.

These tables and `users` columns were added to the models without a migration, so a
database built with `alembic upgrade head` was missing them and registration failed.
The server defaults fill existing rows with the values the models use for new ones.

Revision ID: 720197f266a5
Revises: a93ef862abc0
Create Date: 2026-12-26 07:51:05.243962

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '720197f266a5'
down_revision: Union[str, Sequence[str], None] = 'a93ef862abc0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('subscriptions',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=True),
    sa.Column('stripe_customer_id', sa.String(), nullable=True),
    sa.Column('stripe_subscription_id', sa.String(), nullable=True),
    sa.Column('plan', sa.String(), nullable=False),
    sa.Column('status', sa.String(), nullable=False),
    sa.Column('current_period_end', sa.DateTime(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('subscriptions', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_subscriptions_id'), ['id'], unique=False)
        batch_op.create_index(batch_op.f('ix_subscriptions_stripe_subscription_id'), ['stripe_subscription_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_subscriptions_user_id'), ['user_id'], unique=True)

    op.create_table('usage_records',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('feature', sa.String(), nullable=False),
    sa.Column('period_start', sa.Date(), nullable=False),
    sa.Column('count', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('usage_records', schema=None) as batch_op:
        batch_op.create_index('idx_usage_user_feature_period', ['user_id', 'feature', 'period_start'], unique=False)
        batch_op.create_index(batch_op.f('ix_usage_records_id'), ['id'], unique=False)

    op.create_table('company_research',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('profile_id', sa.Integer(), nullable=True),
    sa.Column('company_name', sa.String(), nullable=False),
    sa.Column('talking_points', sa.Text(), nullable=True),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('checklist', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['profile_id'], ['profiles.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('company_research', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_company_research_id'), ['id'], unique=False)
        batch_op.create_index(batch_op.f('ix_company_research_profile_id'), ['profile_id'], unique=False)

    op.create_table('star_stories',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('profile_id', sa.Integer(), nullable=True),
    sa.Column('title', sa.String(), nullable=False),
    sa.Column('situation', sa.Text(), nullable=True),
    sa.Column('task', sa.Text(), nullable=True),
    sa.Column('action', sa.Text(), nullable=True),
    sa.Column('result', sa.Text(), nullable=True),
    sa.Column('tags', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['profile_id'], ['profiles.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('star_stories', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_star_stories_id'), ['id'], unique=False)
        batch_op.create_index(batch_op.f('ix_star_stories_profile_id'), ['profile_id'], unique=False)

    op.create_table('interview_events',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('profile_id', sa.Integer(), nullable=True),
    sa.Column('job_application_id', sa.Integer(), nullable=True),
    sa.Column('company', sa.String(), nullable=False),
    sa.Column('position', sa.String(), nullable=False),
    sa.Column('event_type', sa.String(), nullable=False),
    sa.Column('scheduled_date', sa.String(), nullable=False),
    sa.Column('scheduled_time', sa.String(), nullable=True),
    sa.Column('duration_minutes', sa.Integer(), nullable=True),
    sa.Column('location', sa.String(), nullable=True),
    sa.Column('meeting_link', sa.String(), nullable=True),
    sa.Column('interviewer_names', sa.Text(), nullable=True),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('is_completed', sa.Boolean(), nullable=True),
    sa.Column('follow_up_date', sa.String(), nullable=True),
    sa.Column('follow_up_done', sa.Boolean(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['job_application_id'], ['job_applications.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['profile_id'], ['profiles.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('interview_events', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_interview_events_id'), ['id'], unique=False)
        batch_op.create_index(batch_op.f('ix_interview_events_profile_id'), ['profile_id'], unique=False)

    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.add_column(sa.Column('email_verified', sa.Boolean(), server_default=sa.false(), nullable=True))
        batch_op.add_column(sa.Column('email_notifications', sa.Boolean(), server_default=sa.true(), nullable=True))
        batch_op.add_column(sa.Column('email_verification_token', sa.String(), nullable=True))
        batch_op.add_column(sa.Column('email_nudges', sa.Boolean(), server_default=sa.true(), nullable=True))
        batch_op.add_column(sa.Column('email_weekly_digest', sa.Boolean(), server_default=sa.true(), nullable=True))
        batch_op.add_column(sa.Column('email_reengagement', sa.Boolean(), server_default=sa.true(), nullable=True))
        batch_op.add_column(sa.Column('last_active_at', sa.DateTime(), nullable=True))
        batch_op.add_column(sa.Column('onboarding_completed', sa.Boolean(), server_default=sa.false(), nullable=True))
        batch_op.add_column(sa.Column('onboarding_dismissed', sa.Boolean(), server_default=sa.false(), nullable=True))
        batch_op.add_column(sa.Column('onboarding_step', sa.Integer(), server_default='0', nullable=True))



def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.drop_column('onboarding_step')
        batch_op.drop_column('onboarding_dismissed')
        batch_op.drop_column('onboarding_completed')
        batch_op.drop_column('last_active_at')
        batch_op.drop_column('email_reengagement')
        batch_op.drop_column('email_weekly_digest')
        batch_op.drop_column('email_nudges')
        batch_op.drop_column('email_verification_token')
        batch_op.drop_column('email_notifications')
        batch_op.drop_column('email_verified')

    with op.batch_alter_table('interview_events', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_interview_events_profile_id'))
        batch_op.drop_index(batch_op.f('ix_interview_events_id'))

    op.drop_table('interview_events')
    with op.batch_alter_table('star_stories', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_star_stories_profile_id'))
        batch_op.drop_index(batch_op.f('ix_star_stories_id'))

    op.drop_table('star_stories')
    with op.batch_alter_table('company_research', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_company_research_profile_id'))
        batch_op.drop_index(batch_op.f('ix_company_research_id'))

    op.drop_table('company_research')
    with op.batch_alter_table('usage_records', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_usage_records_id'))
        batch_op.drop_index('idx_usage_user_feature_period')

    op.drop_table('usage_records')
    with op.batch_alter_table('subscriptions', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_subscriptions_user_id'))
        batch_op.drop_index(batch_op.f('ix_subscriptions_stripe_subscription_id'))
        batch_op.drop_index(batch_op.f('ix_subscriptions_id'))

    op.drop_table('subscriptions')
