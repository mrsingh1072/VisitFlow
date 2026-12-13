"""Accounts, revocable sessions and ownership. Legacy records remain unclaimed."""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("users",
        sa.Column("email",sa.String(254),nullable=False),
        sa.Column("name",sa.String(150),nullable=False),
        sa.Column("password_hash",sa.String(512),nullable=False),
        sa.Column("id",sa.Uuid(),nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False),
        sa.Column("updated_at",sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False),
        sa.PrimaryKeyConstraint("id",name="pk_users"),
        sa.UniqueConstraint("email",name="uq_users_email"))
    op.create_table("auth_sessions",
        sa.Column("token_hash",sa.String(64),nullable=False),
        sa.Column("user_id",sa.Uuid(),nullable=False),
        sa.Column("kind",sa.String(10),nullable=False),
        sa.Column("expires_at",sa.DateTime(timezone=True),nullable=False),
        sa.PrimaryKeyConstraint("token_hash",name="pk_auth_sessions"),
        sa.ForeignKeyConstraint(["user_id"],["users.id"],name="fk_auth_sessions_user_id_users",ondelete="CASCADE"))
    op.create_index("ix_auth_sessions_user_id","auth_sessions",["user_id"])
    op.create_index("ix_auth_sessions_expires_at","auth_sessions",["expires_at"])
    op.create_table("auth_throttles",
        sa.Column("key",sa.String(64),nullable=False),
        sa.Column("attempts",sa.Integer(),nullable=False),
        sa.Column("expires_at",sa.DateTime(timezone=True),nullable=False),
        sa.PrimaryKeyConstraint("key",name="pk_auth_throttles"))
    # SQLite supports adding a nullable REFERENCES column without rebuilding child tables.
    if op.get_bind().dialect.name == "sqlite":
        op.execute("ALTER TABLE leads ADD COLUMN owner_id CHAR(32) REFERENCES users(id)")
    else:
        op.add_column("leads",sa.Column("owner_id",sa.Uuid(),sa.ForeignKey("users.id",
        name="fk_leads_owner_id_users"),nullable=True))
    op.create_index("ix_leads_owner_id","leads",["owner_id"])

def downgrade():
    op.drop_index("ix_leads_owner_id",table_name="leads")
    if op.get_bind().dialect.name == "sqlite":
        op.execute("ALTER TABLE leads DROP COLUMN owner_id")
    else:
        op.drop_constraint("fk_leads_owner_id_users","leads",type_="foreignkey")
        op.drop_column("leads","owner_id")
    op.drop_table("auth_throttles")
    op.drop_index("ix_auth_sessions_expires_at",table_name="auth_sessions")
    op.drop_index("ix_auth_sessions_user_id",table_name="auth_sessions")
    op.drop_table("auth_sessions")
    op.drop_table("users")
