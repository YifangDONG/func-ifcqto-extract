"""
IFC Qto Extract - Extract quantity take-off data from IFC files.

Uses Data Fallback Strategy:
1. Qto_* Property Sets (most accurate)
2. Pset_* Property Sets
3. Type Definition properties
4. Geometry Calculation (fallback)
"""

from .ifc_qto_extract import (
    IFCQtoExtractNode,
    QtoResult,
    extract_ifc_qto,
    IFCVersion,
    IFCSemanticLayer,
    GeometryMixin,
    HAS_GEOMETRY_SUPPORT,
)

__version__ = "1.0.0"
__all__ = [
    "IFCQtoExtractNode",
    "QtoResult", 
    "extract_ifc_qto",
    "IFCVersion",
    "IFCSemanticLayer",
    "GeometryMixin",
    "HAS_GEOMETRY_SUPPORT",
]
