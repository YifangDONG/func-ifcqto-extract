"""
IFC Qto Extract Node

Extract Length and Volume quantities from IFC elements using the Data Fallback Strategy:
1. Qto_* Property Sets (most accurate)
2. Pset_* Property Sets
3. Type Definition properties
4. Geometry Calculation (fallback)

Input:
    - ifc_file_path: Path to the IFC file
    - element_types: List of IFC element types (e.g., ["IfcPile", "IfcWall"])

Output:
    - List of elements with GUID, type, name, length, volume, and source tracking
"""

from typing import Set, List, Dict, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum
import json

import ifcopenshell
import ifcopenshell.util.element

# Optional geometry imports
try:
    import ifcopenshell.geom
    import numpy as np
    HAS_GEOMETRY_SUPPORT = True
except ImportError:
    HAS_GEOMETRY_SUPPORT = False
    np = None  # type: ignore


# ============ Enums (from SKILL.md) ============

class IFCVersion(Enum):
    """Supported IFC versions"""
    IFC2X3 = "IFC2X3"
    IFC4 = "IFC4"
    IFC4X3 = "IFC4X3"


class IFCSemanticLayer(Enum):
    """IFC semantic layers"""
    SPATIAL = "spatial"
    PHYSICAL = "physical"
    LOGICAL = "logical"
    TYPE = "type"
    RELATIONSHIP = "relationship"
    PROPERTY = "property"
    GEOMETRY = "geometry"
    MATERIAL = "material"


# ============ Data Structure (with Source Tracking) ============

@dataclass
class QtoResult:
    """Result structure for quantity extraction with source tracking"""
    guid: str
    ifc_type: str
    name: Optional[str] = None
    length: Optional[float] = None
    length_source: Optional[str] = None
    volume: Optional[float] = None
    volume_source: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "guid": self.guid,
            "type": self.ifc_type,
            "name": self.name,
            "length": self.length,
            "length_source": self.length_source,
            "volume": self.volume,
            "volume_source": self.volume_source
        }


# ============ Geometry Mixin (from geometry.md) ============

class GeometryMixin:
    """Mixin for geometry-enabled nodes - caches settings for performance"""
    
    _geom_settings = None  # Class-level cache
    
    @classmethod
    def get_geom_settings(cls):
        """Get cached geometry settings"""
        if cls._geom_settings is None and HAS_GEOMETRY_SUPPORT:
            cls._geom_settings = ifcopenshell.geom.settings()
        return cls._geom_settings
    
    def create_shape(self, element):
        """Create geometry shape for element"""
        settings = self.get_geom_settings()
        return ifcopenshell.geom.create_shape(settings, element)
    
    def get_mesh_data(self, element) -> Tuple[Optional[Any], Optional[Any]]:
        """Extract vertices and faces from element geometry"""
        if not HAS_GEOMETRY_SUPPORT:
            return None, None
        try:
            shape = self.create_shape(element)
            geometry = shape.geometry
            
            verts = geometry.verts
            faces = geometry.faces
            
            vertices = np.array(verts).reshape(-1, 3)
            triangles = np.array(faces).reshape(-1, 3)
            
            return vertices, triangles
        except Exception:
            return None, None
    
    def get_bounding_box(self, element) -> Optional[Dict[str, float]]:
        """Get element bounding box dimensions"""
        vertices, _ = self.get_mesh_data(element)
        if vertices is None:
            return None
        
        min_coords = vertices.min(axis=0)
        max_coords = vertices.max(axis=0)
        dimensions = max_coords - min_coords
        
        return {
            'width': float(dimensions[0]),
            'depth': float(dimensions[1]),
            'height': float(dimensions[2])
        }
    
    def calculate_volume(self, element) -> Optional[float]:
        """Calculate volume using signed tetrahedron method (vectorized)"""
        vertices, triangles = self.get_mesh_data(element)
        if vertices is None or triangles is None:
            return None
        
        v0 = vertices[triangles[:, 0]]
        v1 = vertices[triangles[:, 1]]
        v2 = vertices[triangles[:, 2]]
        
        cross = np.cross(v1, v2)
        volume = np.sum(np.einsum('ij,ij->i', v0, cross)) / 6.0
        
        return abs(float(volume))


# ============ Main Node Class ============

class IFCQtoExtractNode(GeometryMixin):
    """
    Node for extracting Qto (Length and Volume) from IFC elements.
    
    Uses Data Fallback Strategy:
    1. Qto_* Property Sets
    2. Pset_* Property Sets  
    3. Type Definition
    4. Geometry Calculation
    
    Semantic Layers: PHYSICAL, PROPERTY, GEOMETRY
    Supported Versions: IFC2X3, IFC4, IFC4X3
    """
    
    # Required declarations (from SKILL.md)
    SUPPORTED_VERSIONS: Set[IFCVersion] = {
        IFCVersion.IFC2X3, 
        IFCVersion.IFC4, 
        IFCVersion.IFC4X3
    }
    SEMANTIC_LAYERS: Set[IFCSemanticLayer] = {
        IFCSemanticLayer.PHYSICAL, 
        IFCSemanticLayer.PROPERTY,
        IFCSemanticLayer.GEOMETRY
    }
    
    # Quantity names to search
    LENGTH_NAMES = ["Length", "NominalLength", "GrossLength", "NetLength", "Height"]
    VOLUME_NAMES = ["Volume", "GrossVolume", "NetVolume", "NominalVolume"]
    
    def __init__(self, file_path: Optional[str] = None):
        if not self.SEMANTIC_LAYERS:
            raise ValueError(f"{self.__class__.__name__} must declare SEMANTIC_LAYERS")
        
        self._ifc: Optional[ifcopenshell.file] = None
        self._file_path: Optional[str] = None
        
        if file_path:
            self.load(file_path)
    
    def load(self, file_path: str) -> 'IFCQtoExtractNode':
        """Load IFC file"""
        self._ifc = ifcopenshell.open(file_path)
        self._file_path = file_path
        self._validate_version()
        return self
    
    def _validate_version(self) -> None:
        """Validate IFC version is supported"""
        if not self._ifc:
            return
        schema = self._ifc.schema
        version = self._detect_version(schema)
        if version and version not in self.SUPPORTED_VERSIONS:
            raise ValueError(f"IFC version {schema} not supported")
    
    def _detect_version(self, schema: str) -> Optional[IFCVersion]:
        """Detect IFC version from schema string"""
        if 'IFC2X3' in schema.upper():
            return IFCVersion.IFC2X3
        elif 'IFC4X3' in schema.upper():
            return IFCVersion.IFC4X3
        elif 'IFC4' in schema.upper():
            return IFCVersion.IFC4
        return None
    
    # ============ Data Fallback Strategy (from geometry.md) ============
    
    def get_quantity_with_fallback(
        self, 
        element, 
        quantity_names: List[str],
        use_geometry: bool = True
    ) -> Tuple[Optional[float], Optional[str]]:
        """
        Get quantity value with fallback strategy.
        Returns (value, source) tuple.
        """
        # 1. Try Qto property sets first
        qtos = ifcopenshell.util.element.get_psets(element, qtos_only=True)
        for qto_name, props in qtos.items():
            for qty_name in quantity_names:
                if qty_name in props and props[qty_name] is not None:
                    return (props[qty_name], f"{qto_name}.{qty_name}")
        
        # 2. Try regular property sets
        psets = ifcopenshell.util.element.get_psets(element, psets_only=True)
        for pset_name, props in psets.items():
            for qty_name in quantity_names:
                if qty_name in props and props[qty_name] is not None:
                    return (props[qty_name], f"{pset_name}.{qty_name}")
        
        # 3. Try type definition properties
        element_type = ifcopenshell.util.element.get_type(element)
        if element_type:
            type_psets = ifcopenshell.util.element.get_psets(element_type)
            for pset_name, props in type_psets.items():
                for qty_name in quantity_names:
                    if qty_name in props and props[qty_name] is not None:
                        return (props[qty_name], f"Type:{pset_name}.{qty_name}")
        
        # 4. No property found - geometry fallback will be handled separately
        return (None, None)
    
    def get_length_with_fallback(self, element) -> Tuple[Optional[float], Optional[str]]:
        """Get length using fallback strategy, with geometry calculation as last resort"""
        # Try property-based sources first
        value, source = self.get_quantity_with_fallback(element, self.LENGTH_NAMES)
        if value is not None:
            return (value, source)
        
        # Fallback to geometry: use bounding box height (Z-axis for vertical elements)
        bbox = self.get_bounding_box(element)
        if bbox:
            return (bbox['height'], "geometry_calculated")
        
        return (None, None)
    
    def get_volume_with_fallback(self, element) -> Tuple[Optional[float], Optional[str]]:
        """Get volume using fallback strategy, with geometry calculation as last resort"""
        # Try property-based sources first
        value, source = self.get_quantity_with_fallback(element, self.VOLUME_NAMES)
        if value is not None:
            return (value, source)
        
        # Fallback to geometry calculation
        volume = self.calculate_volume(element)
        if volume is not None:
            return (volume, "geometry_calculated")
        
        return (None, None)
    
    # ============ Main Extraction Method ============
    
    def extract_qto(self, element_types: List[str]) -> List[QtoResult]:
        """
        Extract Qto data for specified element types.
        
        Args:
            element_types: List of IFC element types (e.g., ["IfcPile", "IfcWall"])
            
        Returns:
            List of QtoResult objects with extracted quantities and source tracking
        """
        if not self._ifc:
            raise ValueError("No IFC file loaded. Call load() first.")
        
        results: List[QtoResult] = []
        
        for element_type in element_types:
            elements = self._ifc.by_type(element_type)
            
            for element in elements:
                # Get length with fallback
                length, length_source = self.get_length_with_fallback(element)
                
                # Get volume with fallback
                volume, volume_source = self.get_volume_with_fallback(element)
                
                result = QtoResult(
                    guid=element.GlobalId,
                    ifc_type=element.is_a(),
                    name=getattr(element, 'Name', None),
                    length=length,
                    length_source=length_source,
                    volume=volume,
                    volume_source=volume_source
                )
                
                results.append(result)
        
        return results
    
    # ============ JSON Output (from SKILL.md) ============
    
    def extract_qto_dict(self, element_types: List[str]) -> Dict[str, Any]:
        """Extract Qto data and return as dictionary"""
        results = self.extract_qto(element_types)
        
        return {
            "elements": [r.to_dict() for r in results],
            "metadata": {
                "schema": self._ifc.schema if self._ifc else None,
                "file_path": self._file_path,
                "element_types": element_types,
                "count": len(results)
            }
        }
    
    def extract_qto_json(self, element_types: List[str]) -> str:
        """Extract Qto data and return as JSON string"""
        return json.dumps(self.extract_qto_dict(element_types), indent=2, ensure_ascii=False)


# ============ Convenience Function ============

def extract_ifc_qto(ifc_file_path: str, element_types: List[str]) -> Dict[str, Any]:
    """
    Extract Qto (Length and Volume) from IFC file for specified element types.
    
    Uses Data Fallback Strategy:
    1. Qto_* Property Sets (most accurate)
    2. Pset_* Property Sets
    3. Type Definition properties
    4. Geometry Calculation (fallback)
    
    Args:
        ifc_file_path: Path to the IFC file
        element_types: List of IFC element types (e.g., ["IfcPile", "IfcWall"])
        
    Returns:
        Dictionary with elements (guid, type, name, length, volume, sources) and metadata
    """
    node = IFCQtoExtractNode(ifc_file_path)
    return node.extract_qto_dict(element_types)


# ============ CLI Support ============

if __name__ == "__main__":
    import sys
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Extract Qto (Length and Volume) from IFC files with fallback to geometry"
    )
    parser.add_argument("ifc_file", help="Path to the IFC file")
    parser.add_argument("element_types", nargs="+", help="IFC element types (e.g., IfcPile IfcWall)")
    parser.add_argument("-o", "--output", help="Output file path (default: stdout)")
    
    args = parser.parse_args()
    
    try:
        result = extract_ifc_qto(args.ifc_file, args.element_types)
        json_output = json.dumps(result, indent=2, ensure_ascii=False)
        
        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(json_output)
            print(f"Output written to {args.output}")
        else:
            print(json_output)
            
    except FileNotFoundError:
        print(f"Error: IFC file not found: {args.ifc_file}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
