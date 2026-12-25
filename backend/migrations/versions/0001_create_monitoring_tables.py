"""Create monitoring tables"""

from alembic import op
import sqlalchemy as sa


revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    demo = op.create_table('demo_state',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('mode', sa.String(length=16), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.bulk_insert(demo, [{"id": 1, "mode": "healthy"}])
    op.create_table('users',
        sa.Column('id', sa.String(length=32), nullable=False),
        sa.Column('email', sa.String(length=320), nullable=False),
        sa.Column('password_hash', sa.String(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('email')
    )
    op.create_table('login_sessions',
        sa.Column('token_hash', sa.String(length=64), nullable=False),
        sa.Column('user_id', sa.String(length=32), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('token_hash')
    )
    op.create_index(op.f('ix_login_sessions_expires_at'), 'login_sessions', ['expires_at'], unique=False)
    op.create_index(op.f('ix_login_sessions_user_id'), 'login_sessions', ['user_id'], unique=False)
    op.create_table('monitors',
        sa.Column('id', sa.String(length=32), nullable=False),
        sa.Column('owner_id', sa.String(length=32), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('url', sa.String(length=2048), nullable=False),
        sa.Column('interval_seconds', sa.Integer(), nullable=False),
        sa.Column('timeout_ms', sa.Integer(), nullable=False),
        sa.Column('failure_threshold', sa.Integer(), nullable=False),
        sa.Column('expected_status', sa.Integer(), nullable=False),
        sa.Column('enabled', sa.Boolean(), nullable=False),
        sa.Column('public', sa.Boolean(), nullable=False),
        sa.Column('slack_webhook', sa.String(length=500), nullable=True),
        sa.Column('alert_email', sa.String(length=320), nullable=True),
        sa.Column('certificate_warning_days', sa.Integer(), nullable=False),
        sa.Column('certificate_expires_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('certificate_checked_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('next_check_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_checked_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('first_failure_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('failure_streak', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(length=16), nullable=False),
        sa.Column('revision', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['owner_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_monitors_due', 'monitors', ['enabled', 'next_check_at'], unique=False)
    op.create_index(op.f('ix_monitors_owner_id'), 'monitors', ['owner_id'], unique=False)
    op.create_table('checks',
        sa.Column('id', sa.String(length=32), nullable=False),
        sa.Column('monitor_id', sa.String(length=32), nullable=False),
        sa.Column('scheduled_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('revision', sa.Integer(), nullable=False),
        sa.Column('checked_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('success', sa.Boolean(), nullable=True),
        sa.Column('status_code', sa.Integer(), nullable=True),
        sa.Column('latency_ms', sa.Integer(), nullable=True),
        sa.Column('error', sa.String(length=160), nullable=True),
        sa.ForeignKeyConstraint(['monitor_id'], ['monitors.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_checks_monitor_time', 'checks', ['monitor_id', 'checked_at'], unique=False)
    op.create_index('uq_checks_pending', 'checks', ['monitor_id'], unique=True, postgresql_where=sa.text('checked_at IS NULL'), sqlite_where=sa.text('checked_at IS NULL'))
    op.create_table('incidents',
        sa.Column('id', sa.String(length=32), nullable=False),
        sa.Column('monitor_id', sa.String(length=32), nullable=False),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('resolved_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('reason', sa.String(length=160), nullable=False),
        sa.Column('resolution', sa.String(length=32), nullable=True),
        sa.ForeignKeyConstraint(['monitor_id'], ['monitors.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_incidents_monitor_time', 'incidents', ['monitor_id', 'started_at'], unique=False)
    op.create_index('uq_incidents_open', 'incidents', ['monitor_id'], unique=True, postgresql_where=sa.text('resolved_at IS NULL'), sqlite_where=sa.text('resolved_at IS NULL'))
    op.create_table('notifications',
        sa.Column('id', sa.String(length=32), nullable=False),
        sa.Column('monitor_id', sa.String(length=32), nullable=False),
        sa.Column('event_key', sa.String(length=100), nullable=False),
        sa.Column('channel', sa.String(length=16), nullable=False),
        sa.Column('destination', sa.String(length=500), nullable=False),
        sa.Column('message', sa.String(length=500), nullable=False),
        sa.Column('state', sa.String(length=16), nullable=False),
        sa.Column('attempts', sa.Integer(), nullable=False),
        sa.Column('next_attempt_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('delivered_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_error', sa.String(length=160), nullable=True),
        sa.ForeignKeyConstraint(['monitor_id'], ['monitors.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('monitor_id', 'event_key', 'channel')
    )
    op.create_index('ix_notifications_due', 'notifications', ['state', 'next_attempt_at'], unique=False)


def downgrade():
    op.drop_index('ix_notifications_due', table_name='notifications')
    op.drop_table('notifications')
    op.drop_index('uq_incidents_open', table_name='incidents', postgresql_where=sa.text('resolved_at IS NULL'), sqlite_where=sa.text('resolved_at IS NULL'))
    op.drop_index('ix_incidents_monitor_time', table_name='incidents')
    op.drop_table('incidents')
    op.drop_index('uq_checks_pending', table_name='checks', postgresql_where=sa.text('checked_at IS NULL'), sqlite_where=sa.text('checked_at IS NULL'))
    op.drop_index('ix_checks_monitor_time', table_name='checks')
    op.drop_table('checks')
    op.drop_index(op.f('ix_monitors_owner_id'), table_name='monitors')
    op.drop_index('ix_monitors_due', table_name='monitors')
    op.drop_table('monitors')
    op.drop_index(op.f('ix_login_sessions_user_id'), table_name='login_sessions')
    op.drop_index(op.f('ix_login_sessions_expires_at'), table_name='login_sessions')
    op.drop_table('login_sessions')
    op.drop_table('users')
    op.drop_table('demo_state')
