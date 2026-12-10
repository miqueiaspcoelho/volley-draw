"""Add championship mode and results.

Revision ID: 20261210_0003
Revises: 20260803_0002
"""
from alembic import op
import sqlalchemy as sa

revision = "20261210_0003"
down_revision = "20260803_0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("matches", sa.Column("mode", sa.String(20), nullable=False, server_default="casual"))
    op.create_table("championship_games",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("match_id", sa.Integer(), sa.ForeignKey("matches.id"), nullable=False),
        sa.Column("team_a", sa.String(200), nullable=False),
        sa.Column("team_b", sa.String(200), nullable=False),
        sa.Column("score_a", sa.Integer(), nullable=False),
        sa.Column("score_b", sa.Integer(), nullable=False),
        sa.CheckConstraint("team_a != team_b", name="ck_championship_games_distinct_teams"),
        sa.CheckConstraint("score_a >= 0 AND score_b >= 0 AND score_a != score_b", name="ck_championship_games_scores"),
    )
    op.create_index("ix_championship_games_match_id", "championship_games", ["match_id"])
    op.create_table("championship_rooms",
        sa.Column("match_id", sa.Integer(), sa.ForeignKey("matches.id"), primary_key=True),
        sa.Column("code", sa.String(6), unique=True),
        sa.Column("encrypted_token", sa.Text()),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("published_revision", sa.Integer(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("pending_snapshot", sa.JSON()),
        sa.Column("pending_revision", sa.Integer()),
        sa.Column("last_published_at", sa.DateTime(timezone=True)),
        sa.Column("creation_started_at", sa.DateTime(timezone=True)),
        sa.Column("expires_at", sa.DateTime(timezone=True)),
        sa.Column("lease_id", sa.String(32)),
        sa.Column("lease_until", sa.DateTime(timezone=True)),
        sa.Column("error", sa.String(40)),
    )


def downgrade() -> None:
    op.drop_table("championship_rooms")
    op.drop_index("ix_championship_games_match_id", table_name="championship_games")
    op.drop_table("championship_games")
    op.drop_column("matches", "mode")
