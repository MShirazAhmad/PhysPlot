"""Workflow step for a transformation with several input and/or output columns."""

from __future__ import annotations

from .base import WorkflowStep
from .fields import field

MODULE_ID = "physplot.steps.transform_columns"
MODULE_VERSION = "1.0.0"
MODULE_REVISION = "2026-12-17-r1"
MODULE_API_VERSION = "1"
MODULE_COMPATIBILITY = "v1"
MODULE_STATUS = "stable"


class TransformColumnsStep(WorkflowStep):
    display_name = "Transform Columns"

    def __init__(self, input_columns, function_name, outputs, input_column_numbers=None, enabled=True):
        self.input_columns = list(input_columns)
        self.function_name = function_name
        self.outputs = list(outputs)
        self.input_column_numbers = list(input_column_numbers) if input_column_numbers else None
        self.enabled = enabled

    def apply(self, physplot, allow_column_number_fallback: bool = False):
        dataset = physplot.dataset
        references = []
        for position, name in enumerate(self.input_columns):
            if dataset is not None and name not in dataset.dataframe.columns:
                numbers = self.input_column_numbers
                if allow_column_number_fallback and numbers and position < len(numbers):
                    references.append(numbers[position])
                    continue
                raise ValueError(f"Column '{name}' not found.")
            references.append(name)
        return physplot.transform_many(references, self.function_name, self.outputs, record=False)

    @classmethod
    def template(cls, columns=()):
        columns = list(columns) or ["Column 1", "Column 2"]
        second = columns[1] if len(columns) > 1 else columns[0]
        return cls([columns[0], second], "sum_columns", ["A + B"], [1, 2])

    def _describe_fields(self) -> dict:
        from physplot.core.multi_transforms import list_multi_transforms

        return {
            "input_columns": field(self.input_columns, "literal", label="Input columns", python_type=list),
            "function_name": field(self.function_name, "choice", label="Function",
                                   choices=list_multi_transforms(), editable=True),
            "outputs": field(self.outputs, "literal", label="Output columns", python_type=list),
            "input_column_numbers": field(self.input_column_numbers, "literal", label="Input column numbers",
                                          python_type=list, optional=True),
        }

    def to_code(self) -> str:
        return self._format_code(
            [
                ("input_columns", self.input_columns),
                ("input_column_numbers", self.input_column_numbers),
                ("function_name", self.function_name),
                ("outputs", self.outputs),
            ]
        )
