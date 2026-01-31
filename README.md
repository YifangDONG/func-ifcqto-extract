# IFC Qto Extract

Extract Quantity Take-off (Qto) data from IFC files - specifically **Length** and **Volume** quantities for specified element types.

## Features

- Extract Length and Volume quantities from IFC elements
- **Dual extraction mode**: First tries Qto property sets, then falls back to geometry calculation
- Support for multiple IFC versions: IFC2X3, IFC4, IFC4X3
- Dynamic element type filtering
- Multiple output formats: Python objects, dict, or JSON
- Command-line interface support
- Source tracking: Know whether values came from Qto properties or geometry calculation

## Installation

```bash
pip install -r requirements.txt
```

**Note**: For geometry-based calculations, `numpy` is also required (automatically installed with ifcopenshell).

## Usage

### Python API

```python
from ifc_qto_extract import extract_ifc_qto, IFCQtoExtractNode

# Simple usage with convenience function (geometry fallback enabled by default)
result = extract_ifc_qto("model.ifc", ["IfcPile", "IfcColumn"])

for element in result["elements"]:
    print(f"GUID: {element['guid']}")
    print(f"Type: {element['type']}")
    print(f"Name: {element['name']}")
    print(f"Length: {element['length']} (source: {element['length_source']})")
    print(f"Volume: {element['volume']} (source: {element['volume_source']})")
    print("---")

# Disable geometry fallback (only use Qto properties)
result = extract_ifc_qto("model.ifc", ["IfcPile"], calculate_from_geometry=False)

# Using the node class directly
node = IFCQtoExtractNode("model.ifc")
results = node.extract_qto(["IfcWall", "IfcSlab"])

# Get JSON output
json_str = node.extract_qto_json(["IfcBeam"])
```

### Command Line

```bash
# Extract quantities (with geometry fallback enabled)
python ifc_qto_extract.py model.ifc IfcPile IfcColumn

# Save to file
python ifc_qto_extract.py model.ifc IfcWall IfcSlab -o output.json

# Disable geometry calculation fallback
python ifc_qto_extract.py model.ifc IfcPile --no-geometry
```

## Output Format

```json
{
  "elements": [
    {
      "guid": "0EkQjT$PR7R97tYSNAPPo$",
      "type": "IfcPile",
      "name": "Pile-001",
      "length": 12.5,
      "length_source": "Qto_DeepFoundationBaseQuantities.Length",
      "volume": 2.45,
      "volume_source": "Qto_DeepFoundationBaseQuantities.Volume"
    },
    {
      "guid": "1abc123...",
      "type": "IfcPile",
      "name": "Pile-002",
      "length": 2.15,
      "length_source": "geometry_calculated",
      "volume": 0.137,
      "volume_source": "geometry_calculated"
    }
  ],
  "metadata": {
    "schema": "IFC4",
    "file_path": "model.ifc",
    "element_types": ["IfcPile"],
    "count": 2,
    "geometry_fallback_enabled": true
  }
}
```

## Data Sources

### 1. Qto Property Sets (Primary)

The node first searches for quantities in `Qto_*` property sets:

**Length properties searched:**
- `Length`, `NominalLength`, `GrossLength`, `NetLength`

**Volume properties searched:**
- `Volume`, `GrossVolume`, `NetVolume`, `NominalVolume`

### 2. Geometry Calculation (Fallback)

When Qto properties are not available, the node calculates from element geometry:

- **Length**: Calculated from the Z-axis dimension of the bounding box (suitable for vertical elements like piles, columns)
- **Volume**: Calculated from mesh geometry using the signed tetrahedron method

## Common Qto Property Sets

| Element Type | Qto Property Set |
|--------------|------------------|
| IfcPile | Qto_DeepFoundationBaseQuantities |
| IfcWall | Qto_WallBaseQuantities |
| IfcColumn | Qto_ColumnBaseQuantities |
| IfcBeam | Qto_BeamBaseQuantities |
| IfcSlab | Qto_SlabBaseQuantities |
| IfcDoor | Qto_DoorBaseQuantities |
| IfcWindow | Qto_WindowBaseQuantities |

## License

MIT
