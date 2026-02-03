"""Initial migration - create shortened_urls table

Revision ID: 001
Revises: 
Create Date: 2026-02-03 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'shortened_urls',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('code', sa.String(length=20), nullable=False),
        sa.Column('original_url', sa.String(length=2048), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('click_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('last_accessed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_shortened_urls_code'), 'shortened_urls', ['code'], unique=True)
    op.create_index(op.f('ix_shortened_urls_id'), 'shortened_urls', ['id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_shortened_urls_id'), table_name='shortened_urls')
    op.drop_index(op.f('ix_shortened_urls_code'), table_name='shortened_urls')
    op.drop_table('shortened_urls')
