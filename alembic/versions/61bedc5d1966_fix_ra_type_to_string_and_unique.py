"""fix_ra_type_to_string_and_unique

Revision ID: 61bedc5d1966
Revises: 67eb66623082
Create Date: 2026-06-25 16:47:20.687347

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '61bedc5d1966'
down_revision: Union[str, Sequence[str], None] = '67eb66623082'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('students', recreate='always') as batch_op:
        batch_op.alter_column('ra',
               existing_type=sa.INTEGER(),
               type_=sa.String(),
               nullable=False)
        batch_op.create_unique_constraint('uq_students_ra', ['ra'])


def downgrade() -> None:
    with op.batch_alter_table('students', recreate='always') as batch_op:
        batch_op.drop_constraint('uq_students_ra', type_='unique')
        batch_op.alter_column('ra',
               existing_type=sa.String(),
               type_=sa.INTEGER(),
               nullable=True)
