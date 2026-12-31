"""add_multi_user_profiles_and_org_hierarchy

Revision ID: 8f3a1c92e410
Revises: 52c7c5743e7b
Create Date: 2026-12-31 09:25:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "8f3a1c92e410"
down_revision: Union[str, None] = "52c7c5743e7b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.add_column(sa.Column("username", sa.String(length=64), nullable=True))
        batch_op.add_column(
            sa.Column("org_role", sa.String(length=32), nullable=False, server_default="specialist")
        )
        batch_op.add_column(
            sa.Column("job_title", sa.String(length=140), nullable=False, server_default="Team Member")
        )
        batch_op.add_column(
            sa.Column("department_code", sa.String(length=16), nullable=False, server_default="MGT")
        )
        batch_op.add_column(
            sa.Column("experience_band", sa.String(length=32), nullable=False, server_default="2 yr")
        )
        batch_op.add_column(
            sa.Column("profile_summary", sa.Text(), nullable=False, server_default="")
        )
        batch_op.add_column(
            sa.Column("skills_json", sa.JSON(), nullable=False, server_default="[]")
        )
        batch_op.add_column(
            sa.Column("allowed_modules_json", sa.JSON(), nullable=False, server_default="[]")
        )
        batch_op.add_column(
            sa.Column("must_reset_password", sa.Boolean(), nullable=False, server_default=sa.text("0"))
        )
        batch_op.add_column(
            sa.Column("password_changed_at", sa.DateTime(timezone=True), nullable=True)
        )
        batch_op.add_column(
            sa.Column("reporting_to_user_id", sa.String(length=36), nullable=True)
        )
        batch_op.create_index("ix_users_username", ["username"], unique=False)
        batch_op.create_index("ix_users_org_role", ["org_role"], unique=False)
        batch_op.create_index("ix_users_department_code", ["department_code"], unique=False)
        batch_op.create_index("ix_users_reporting_to_user_id", ["reporting_to_user_id"], unique=False)
        batch_op.create_unique_constraint("uq_users_tenant_username", ["tenant_id", "username"])

    # Normalize existing Founder rows safely across both SQLite and PostgreSQL
    dialect_name = op.get_bind().dialect.name
    if dialect_name == "postgresql":
        op.execute(
            """
            UPDATE users
            SET org_role = 'admin',
                job_title = 'Founder & CEO',
                department_code = 'MGT',
                experience_band = '20+ yr (Founder)',
                allowed_modules_json = '["*"]'::json,
                username = COALESCE(username, lower(split_part(email, '@', 1)))
            WHERE is_founder = true
            """
        )
    else:
        op.execute(
            """
            UPDATE users
            SET org_role = 'admin',
                job_title = 'Founder & CEO',
                department_code = 'MGT',
                experience_band = '20+ yr (Founder)',
                allowed_modules_json = '["*"]',
                username = COALESCE(username, lower(substr(email, 1, CASE WHEN instr(email, '@') > 1 THEN instr(email, '@') - 1 ELSE length(email) END)))
            WHERE is_founder = 1
            """
        )


def downgrade() -> None:
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.drop_constraint("uq_users_tenant_username", type_="unique")
        batch_op.drop_index("ix_users_reporting_to_user_id")
        batch_op.drop_index("ix_users_department_code")
        batch_op.drop_index("ix_users_org_role")
        batch_op.drop_index("ix_users_username")
        batch_op.drop_column("reporting_to_user_id")
        batch_op.drop_column("password_changed_at")
        batch_op.drop_column("must_reset_password")
        batch_op.drop_column("allowed_modules_json")
        batch_op.drop_column("skills_json")
        batch_op.drop_column("profile_summary")
        batch_op.drop_column("experience_band")
        batch_op.drop_column("department_code")
        batch_op.drop_column("job_title")
        batch_op.drop_column("org_role")
        batch_op.drop_column("username")
