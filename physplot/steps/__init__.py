"""Workflow step classes."""

from .assign_groups import AssignGroupsStep
from .calculate_column import CalculateColumnStep
from .delete_columns import DeleteColumnsStep
from .delete_rows import DeleteRowsStep
from .load_data import LoadDataStep
from .plot_module import PlotModuleStep
from .rename_column import RenameColumnStep
from .set_cell_value import SetCellValueStep
from .set_role import SetRoleStep
from .transform_column import TransformColumnStep
from .transform_columns import TransformColumnsStep

# Step types offered by the GUI "Insert Step..." action, in menu order.
STEP_TYPES = [
    SetRoleStep,
    TransformColumnStep,
    TransformColumnsStep,
    CalculateColumnStep,
    RenameColumnStep,
    SetCellValueStep,
    AssignGroupsStep,
    DeleteRowsStep,
    DeleteColumnsStep,
    PlotModuleStep,
    LoadDataStep,
]

__all__ = [
    "AssignGroupsStep",
    "CalculateColumnStep",
    "DeleteColumnsStep",
    "DeleteRowsStep",
    "LoadDataStep",
    "PlotModuleStep",
    "RenameColumnStep",
    "STEP_TYPES",
    "SetCellValueStep",
    "SetRoleStep",
    "TransformColumnStep",
    "TransformColumnsStep",
]
