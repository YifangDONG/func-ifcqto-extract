# IFC Qto Extract

Extract Quantity Take-off (Qto) data from IFC files - specifically **Length** and **Volume** quantities for specified element types.

## Features

- Extract Length and Volume quantities from IFC elements
- Support for multiple IFC versions: IFC2X3, IFC4, IFC4X3
- Dynamic element type filtering
- Multiple output formats: Python objects, dict, or JSON
- Command-line interface support

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### Python API

```python
from ifc_qto_extract import extract_ifc_qto, IFCQtoExtractNode

# Simple usage with convenience function
result = extract_ifc_qto("model.ifc", ["IfcPile", "IfcColumn"])

for element in result["elements"]:
    print(f"GUID: {element['guid']}")
    print(f"Type: {element['type']}")
    print(f"Name: {element['name']}")
    print(f"Length: {element['length']} ({element['length_qto_name']})")
    print(f"Volume: {element['volume']} ({element['volume_qto_name']})")
    print("---")

# Using the node class directly
node = IFCQtoExtractNode("model.ifc")
results = node.extract_qto(["IfcWall", "IfcSlab"])

# Get JSON output
json_str = node.extract_qto_json(["IfcBeam"])
```

### Command Line

```bash
# Extract quantities and print to stdout
python ifc_qto_extract.py model.ifc IfcPile IfcColumn

# Save to file
python ifc_qto_extract.py model.ifc IfcWall IfcSlab -o output.json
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
      "length_qto_name": "Qto_DeepFoundationBaseQuantities.Length",
      "volume": 2.45,
      "volume_qto_name": "Qto_DeepFoundationBaseQuantities.Volume"
    }
  ],
  "metadata": {
    "schema": "IFC4",
    "file_path": "model.ifc",
    "element_types": ["IfcPile"],
    "count": 1
  }
}
```

## Supported Quantity Properties

The node searches for the following quantity properties in `Qto_*` property sets:

### Length
- `Length`
- `NominalLength`
- `GrossLength`
- `NetLength`

### Volume
- `Volume`
- `GrossVolume`
- `NetVolume`
- `NominalVolume`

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
