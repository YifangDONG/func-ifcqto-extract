"""
IFC Qto Extract Node

This node extracts quantity take-off (Qto) data from IFC files for specified element types.

Input:
    - ifc_file_path: Path to the IFC file
    - element_types: List of IFC element types to extract (e.g., ["IfcPile", "IfcWall"])

Output:
    - List of elements with GUID, type, length, and volume quantities
"""

from typing import Set, List, Dict, Optional, Any, Union
from dataclasses import dataclass, field
from enum import Enum
import json

import ifcopenshell
import ifcopenshell.util.element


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


@dataclass
class QtoResult:
    """Result structure for quantity extraction"""
    guid: str
    ifc_type: str
    name: Optional[str] = None
    length: Optional[float] = None
    length_qto_name: Optional[str] = None
    volume: Optional[float] = None
    volume_qto_name: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            "guid": self.guid,
            "type": self.ifc_type,
            "name": self.name,
            "length": self.length,
            "length_qto_name": self.length_qto_name,
            "volume": self.volume,
            "volume_qto_name": self.volume_qto_name
        }


class IFCQtoExtractNode:
    """
    Node for extracting quantity take-off (Qto) data from IFC files.
    
    Extracts Length and Volume quantities from Qto_* property sets
    for specified IFC element types.
    
    Semantic Layers: PHYSICAL, PROPERTY
    Supported Versions: IFC2X3, IFC4, IFC4X3
    """
    
    SUPPORTED_VERSIONS: Set[IFCVersion] = {
        IFCVersion.IFC2X3, 
        IFCVersion.IFC4, 
        IFCVersion.IFC4X3
    }
    SEMANTIC_LAYERS: Set[IFCSemanticLayer] = {
        IFCSemanticLayer.PHYSICAL, 
        IFCSemanticLayer.PROPERTY
    }
    
    # Common quantity property names to search for
    LENGTH_PROPERTIES = ["Length", "NominalLength", "GrossLength", "NetLength"]
    VOLUME_PROPERTIES = ["Volume", "GrossVolume", "NetVolume", "NominalVolume"]
    
    def __init__(self, file_path: Optional[str] = None):
        """
        Initialize the Qto extraction node.
        
        Args:
            file_path: Optional path to IFC file to load immediately
        """
        self._ifc: Optional[ifcopenshell.file] = None
        self._file_path: Optional[str] = None
        
        if file_path:
            self.load(file_path)
    
    def load(self, file_path: str) -> 'IFCQtoExtractNode':
        """
        Load an IFC file.
        
        Args:
            file_path: Path to the IFC file
            
        Returns:
            Self for method chaining
        """
        self._ifc = ifcopenshell.open(file_path)
        self._file_path = file_path
        self._validate_version()
        return self
    
    def _validate_version(self) -> None:
        """Validate that the IFC version is supported"""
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
    
    def _get_qto_psets(self, element) -> Dict[str, Dict[str, Any]]:
        """
        Get all Qto_* property sets for an element.
        
        Args:
            element: IFC element to get quantities from
            
        Returns:
            Dictionary of Qto property sets
        """
        all_psets = ifcopenshell.util.element.get_psets(element, qtos_only=True)
        return {k: v for k, v in all_psets.items() if k.startswith("Qto_")}
    
    def _find_quantity(
        self, 
        qto_psets: Dict[str, Dict[str, Any]], 
        property_names: List[str]
    ) -> tuple[Optional[float], Optional[str]]:
        """
        Find a quantity value from Qto property sets.
        
        Args:
            qto_psets: Dictionary of Qto property sets
            property_names: List of property names to search for
            
        Returns:
            Tuple of (value, full_qto_name) or (None, None) if not found
        """
        for qto_name, properties in qto_psets.items():
            for prop_name in property_names:
                if prop_name in properties:
                    value = properties[prop_name]
                    if value is not None:
                        full_name = f"{qto_name}.{prop_name}"
                        return (value, full_name)
        return (None, None)
    
    def extract_qto(
        self, 
        element_types: List[str]
    ) -> List[QtoResult]:
        """
        Extract Qto data for specified element types.
        
        Args:
            element_types: List of IFC element types (e.g., ["IfcPile", "IfcWall"])
            
        Returns:
            List of QtoResult objects with extracted quantities
        """
        if not self._ifc:
            raise ValueError("No IFC file loaded. Call load() first.")
        
        results: List[QtoResult] = []
        
        for element_type in element_types:
            elements = self._ifc.by_type(element_type)
            
            for element in elements:
                qto_psets = self._get_qto_psets(element)
                
                # Find length quantity
                length, length_qto = self._find_quantity(qto_psets, self.LENGTH_PROPERTIES)
                
                # Find volume quantity
                volume, volume_qto = self._find_quantity(qto_psets, self.VOLUME_PROPERTIES)
                
                result = QtoResult(
                    guid=element.GlobalId,
                    ifc_type=element.is_a(),
                    name=getattr(element, 'Name', None),
                    length=length,
                    length_qto_name=length_qto,
                    volume=volume,
                    volume_qto_name=volume_qto
                )
                
                results.append(result)
        
        return results
    
    def extract_qto_json(
        self, 
        element_types: List[str]
    ) -> str:
        """
        Extract Qto data and return as JSON string.
        
        Args:
            element_types: List of IFC element types
            
        Returns:
            JSON string with extracted quantities
        """
        results = self.extract_qto(element_types)
        
        output = {
            "elements": [r.to_dict() for r in results],
            "metadata": {
                "schema": self._ifc.schema if self._ifc else None,
                "file_path": self._file_path,
                "element_types": element_types,
                "count": len(results)
            }
        }
        
        return json.dumps(output, indent=2, ensure_ascii=False)
    
    def extract_qto_dict(
        self, 
        element_types: List[str]
    ) -> Dict[str, Any]:
        """
        Extract Qto data and return as dictionary.
        
        Args:
            element_types: List of IFC element types
            
        Returns:
            Dictionary with extracted quantities
        """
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


# Convenience function for simple usage
def extract_ifc_qto(
    ifc_file_path: str, 
    element_types: List[str]
) -> Dict[str, Any]:
    """
    Extract Qto (Length and Volume) from IFC file for specified element types.
    
    This is a convenience function that wraps IFCQtoExtractNode.
    
    Args:
        ifc_file_path: Path to the IFC file
        element_types: List of IFC element types (e.g., ["IfcPile", "IfcWall"])
        
    Returns:
        Dictionary containing:
        - elements: List of dicts with guid, type, name, length, volume, etc.
        - metadata: Schema version, file path, count
        
    Example:
        >>> result = extract_ifc_qto("model.ifc", ["IfcPile", "IfcColumn"])
        >>> for elem in result["elements"]:
        ...     print(f"{elem['guid']}: Length={elem['length']}, Volume={elem['volume']}")
    """
    node = IFCQtoExtractNode(ifc_file_path)
    return node.extract_qto_dict(element_types)


# CLI support
if __name__ == "__main__":
    import sys
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Extract Qto (Length and Volume) quantities from IFC files"
    )
    parser.add_argument(
        "ifc_file", 
        help="Path to the IFC file"
    )
    parser.add_argument(
        "element_types", 
        nargs="+", 
        help="IFC element types to extract (e.g., IfcPile IfcWall)"
    )
    parser.add_argument(
        "-o", "--output", 
        help="Output file path (default: stdout)"
    )
    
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
