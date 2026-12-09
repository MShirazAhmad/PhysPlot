"""PhysPlot data loaders."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from physplot.core.data_warnings import warn_unusable_cells
from physplot.core.dataset import Dataset
from physplot.core.metadata import infer_suggested_role, parse_column_label

from .text_table import read_text_table
from .xrdml import read_xrdml

MODULE_ID = "physplot.loaders.base"
MODULE_VERSION = "1.0.0"
MODULE_REVISION = "2026-09-25-r1"
MODULE_API_VERSION = "1"
MODULE_COMPATIBILITY = "v1"
MODULE_STATUS = "stable"


class BaseLoader:
    loader_id = "base"
    name = "Base Loader"
    supported_extensions: tuple[str, ...] = ()
    file_format = "manual"

    def load(self, source, dataset_name: str | None = None) -> Dataset:
        path = Path(source)
        df = self.read_dataframe(path)
        return self.dataset_from_dataframe(df, dataset_name or path.stem, source_path=path)

    def read_dataframe(self, path: Path) -> pd.DataFrame:
        raise NotImplementedError

    def dataset_from_dataframe(
        self,
        df: pd.DataFrame,
        dataset_name: str,
        source_path: Path | None = None,
    ) -> Dataset:
        df = df.copy()
        df.columns = [str(column) for column in df.columns]
        warn_unusable_cells(df, where=dataset_name)
        column_metadata = build_column_metadata(df)
        metadata = {
            "loader_id": self.loader_id,
            "loader_name": self.name,
            "file_format": self.file_format,
            "dataset_type": "generic",
            "rows": len(df),
            "columns": len(df.columns),
        }
        if df.attrs.get("header_lines"):
            metadata["header_lines"] = list(df.attrs["header_lines"])
        return Dataset(
            name=dataset_name,
            dataframe=df,
            source_path=source_path,
            loader_name=self.name,
            loader_id=self.loader_id,
            column_metadata=column_metadata,
            metadata=metadata,
        )


class CSVLoader(BaseLoader):
    loader_id = "csv"
    name = "CSV Loader"
    supported_extensions = (".csv",)
    file_format = "csv"

    def read_dataframe(self, path: Path) -> pd.DataFrame:
        return read_text_table(path, pd.read_csv)


class TXTLoader(BaseLoader):
    loader_id = "txt"
    name = "TXT Loader"
    supported_extensions = (".txt", ".dat", ".tsv", ".msa")
    file_format = "txt"

    def read_dataframe(self, path: Path) -> pd.DataFrame:
        return read_text_table(path, _read_sniffed_text)


class ExcelLoader(BaseLoader):
    loader_id = "excel"
    name = "Excel Loader"
    supported_extensions = (".xls", ".xlsx")
    file_format = "excel"

    def read_dataframe(self, path: Path) -> pd.DataFrame:
        return _read_excel(path)


class NanoindentationLoader(BaseLoader):
    loader_id = "nanoindentation"
    name = "Nanoindentation Loader"
    supported_extensions = (".csv", ".txt", ".dat", ".xls", ".xlsx")
    file_format = "nanoindentation"

    def read_dataframe(self, path: Path) -> pd.DataFrame:
        suffix = path.suffix.lower()
        if suffix in {".xls", ".xlsx"}:
            return _read_excel(path)
        if suffix == ".csv":
            return read_text_table(path, pd.read_csv)
        return read_text_table(path, _read_sniffed_text)

    def dataset_from_dataframe(
        self,
        df: pd.DataFrame,
        dataset_name: str,
        source_path: Path | None = None,
    ) -> Dataset:
        dataset = super().dataset_from_dataframe(df, dataset_name, source_path=source_path)
        dataset.metadata["dataset_type"] = "nanoindentation"
        dataset.metadata["instrument_family"] = "Agilent/KLA/Keysight"
        return dataset


class XRDMLLoader(BaseLoader):
    loader_id = "xrdml"
    name = "XRDML Loader (Panalytical XRD)"
    supported_extensions = (".xrdml",)
    file_format = "xrdml"

    def read_dataframe(self, path: Path) -> pd.DataFrame:
        frame, metadata = read_xrdml(path)
        frame.attrs["xrdml"] = metadata
        return frame

    def dataset_from_dataframe(
        self,
        df: pd.DataFrame,
        dataset_name: str,
        source_path: Path | None = None,
    ) -> Dataset:
        dataset = super().dataset_from_dataframe(df, dataset_name, source_path=source_path)
        xrdml = dict(df.attrs.get("xrdml", {}))
        dataset.metadata["dataset_type"] = "xrd"
        dataset.metadata["xrdml"] = xrdml
        axis = df.columns[0]
        summed = df.columns[1]  # "Intensity", or "Intensity (sum of N scans)" for repeated scans
        for column, column_metadata in dataset.column_metadata.items():
            column_metadata["suggested_role"] = "X" if column == axis else "Y" if column == summed else "Ignore"
            column_metadata["unit"] = "deg" if column == axis else "counts"
        return dataset


class DataFrameLoader(BaseLoader):
    loader_id = "dataframe"
    name = "DataFrame Loader"
    supported_extensions = ()
    file_format = "dataframe"

    def load(self, source: pd.DataFrame, dataset_name: str | None = None) -> Dataset:
        if not isinstance(source, pd.DataFrame):
            raise TypeError("DataFrameLoader requires a pandas DataFrame.")
        return self.dataset_from_dataframe(source, dataset_name or "dataframe")


class AutoLoader(BaseLoader):
    loader_id = "auto"
    name = "Auto Loader"
    supported_extensions = ()
    file_format = "auto"

    def load(self, source: Any, dataset_name: str | None = None) -> Dataset:
        if isinstance(source, pd.DataFrame):
            dataset = DataFrameLoader().load(source, dataset_name=dataset_name)
            detected_id = dataset.loader_id
        else:
            path = Path(source)
            loader = loader_for_path(path)
            dataset = loader.load(path, dataset_name=dataset_name)
            detected_id = loader.loader_id
        dataset.metadata["detected_loader_id"] = detected_id
        dataset.metadata["loader_id"] = self.loader_id
        dataset.metadata["loader_name"] = self.name
        dataset.loader_id = self.loader_id
        dataset.loader_name = self.name
        return dataset


def _read_sniffed_text(path: Path) -> pd.DataFrame:
    try:
        return pd.read_csv(path, sep=None, engine="python")
    except Exception:
        return pd.read_csv(path, sep=r"\s+")


def _read_excel(path: Path) -> pd.DataFrame:
    try:
        return pd.read_excel(path)
    except Exception as exc:
        if "excel" in str(exc).lower() or type(exc).__name__ in {"OptionError", "BadZipFile", "XLRDError"}:
            raise ValueError(f"'{path.name}' is not a readable Excel workbook ({type(exc).__name__}: {exc}).") from exc
        raise


def build_column_metadata(df: pd.DataFrame) -> dict[str, dict]:
    metadata = {}
    for index, column in enumerate(df.columns, start=1):
        column_name = str(column)
        parsed = parse_column_label(column_name)
        unit = parsed["unit"]
        metadata[column_name] = {
            "title": parsed["title"],
            "source_label": parsed["source_label"],
            "column_number": index,
            "unit": unit,
            "dtype": str(df[column_name].dtype),
            # A format reader that knows the roles (an EMSA energy axis, the first XPS
            # region) gives them for every column; else the role is guessed from the name.
            "suggested_role": (
                df.attrs["suggested_roles"].get(column_name, "Ignore")
                if df.attrs.get("suggested_roles")
                else infer_suggested_role(parsed["title"], unit)
            ),
            "derived": False,
        }
    return metadata


def get_loader(loader: str | BaseLoader = "auto") -> BaseLoader:
    if isinstance(loader, BaseLoader):
        return loader
    loaders = loader_classes()
    try:
        return loaders[str(loader).lower()]()
    except KeyError as exc:
        raise ValueError(f"Unknown loader '{loader}'.") from exc


def loader_classes() -> dict[str, type[BaseLoader]]:
    return {
        "auto": AutoLoader,
        "csv": CSVLoader,
        "txt": TXTLoader,
        "excel": ExcelLoader,
        "nanoindentation": NanoindentationLoader,
        "xrdml": XRDMLLoader,
        "dataframe": DataFrameLoader,
    }


def list_loaders() -> list[BaseLoader]:
    return [loader_cls() for loader_cls in loader_classes().values()]


def loader_for_path(path: Path) -> BaseLoader:
    suffix = path.suffix.lower()
    for loader_cls in (CSVLoader, TXTLoader, ExcelLoader, XRDMLLoader):
        if suffix in loader_cls.supported_extensions:
            return loader_cls()
    from .plugins import plugin_loader_for_suffix  # plugins imports this module

    plugin_loader = plugin_loader_for_suffix(suffix)
    if plugin_loader is not None:
        return plugin_loader
    built_in = ", ".join(sorted({ext for cls in (CSVLoader, TXTLoader, ExcelLoader, XRDMLLoader) for ext in cls.supported_extensions}))
    raise ValueError(
        f"No loader for '{suffix}' files. Built-in formats: {built_in}. To open other formats, add "
        f"FILE_EXTENSIONS = [\"{suffix}\"] to a loader plugin in config/data_importers/."
    )
