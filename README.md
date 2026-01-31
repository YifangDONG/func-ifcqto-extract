# IFC Qto Extract

Extract Quantity Take-off (Qto) data from IFC files - specifically **Length** and **Volume** quantities.

## Data Fallback Strategy

This node implements a robust fallback strategy for quantity extraction:

```
1. Qto_* Property Sets    → Most accurate (authored values)
2. Pset_* Property Sets   → May contain dimensions
3. Type Definition        → Inherited from IfcTypeObject
4. Geometry Calculation   → Computed from 3D mesh (fallback)
```

## Features

- Multi-source quantity extraction with automatic fallback
- Source tracking: know where each value came from
- Vectorized geometry calculations (numpy)
- Support for IFC2X3, IFC4, IFC4X3

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### Python API

```python
from ifc_qto_extract import extract_ifc_qto

result = extract_ifc_qto("model.ifc", ["IfcPile", "IfcColumn"])

for elem in result["elements"]:
    print(f"GUID: {elem['guid']}")
    print(f"Length: {elem['length']} (source: {elem['length_source']})")
    print(f"Volume: {elem['volume']} (source: {elem['volume_source']})")
```

### Command Line

```bash
python ifc_qto_extract.py model.ifc IfcPile IfcColumn
python ifc_qto_extract.py model.ifc IfcWall -o output.json
```

## Output Format

```json
{
  "elements": [
    {
      "guid": "1ea7P_XLb5KgnJs9vk6B35",
      "type": "IfcPile",
      "name": "road bridge - pier pile",
      "length": 2.15,
      "length_source": "geometry_calculated",
      "volume": 0.137,
      "volume_source": "geometry_calculated"
    },
    {
      "guid": "3hqwHdFaf66Oki_1cxKAnF",
      "type": "IfcBeam",
      "name": "bridge road - cross girder",
      "length": 4000.0,
      "length_source": "Qto_BeamBaseQuantities.Length",
      "volume": 0.48,
      "volume_source": "Qto_BeamBaseQuantities.NetVolume"
    }
  ],
  "metadata": {
    "schema": "IFC4",
    "count": 2
  }
}
```

## Source Types

| Source | Description |
|--------|-------------|
| `Qto_*.PropertyName` | From Qto property set (most accurate) |
| `Pset_*.PropertyName` | From regular property set |
| `Type:Pset_*.PropertyName` | Inherited from type definition |
| `geometry_calculated` | Computed from 3D geometry |

## License

MIT
