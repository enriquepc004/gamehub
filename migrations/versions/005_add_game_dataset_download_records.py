"""Associate GameHub downloads with the existing dataset download records."""

import sqlalchemy as sa
from alembic import op

revision = "005"
down_revision = "004"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("ds_download_record") as batch_op:
        batch_op.add_column(sa.Column("game_dataset_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key("fk_ds_download_record_game_dataset", "game_dataset", ["game_dataset_id"], ["id"])


def downgrade():
    op.execute("DELETE FROM ds_download_record WHERE game_dataset_id IS NOT NULL")
    with op.batch_alter_table("ds_download_record") as batch_op:
        batch_op.drop_constraint("fk_ds_download_record_game_dataset", type_="foreignkey")
        batch_op.drop_column("game_dataset_id")
