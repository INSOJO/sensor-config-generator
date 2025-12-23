# Auto Sensor Setup Generator

CLI tool that **automates CircuitPython telemetry firmware generation** by extracting sensor initialization code and readable attributes from official Adafruit driver documentation and injecting them into a reusable firmware template.

## What It Does
- Fetches CircuitPython sensor docs
- Extracts usage examples
- Detects readable sensor attributes
- Generates standardized getter functions
- Injects everything into a template
- Outputs a ready-to-flash `code.py`

## Why It Exists
Manual sensor setup is repetitive and error-prone.  
This tool **standardizes and accelerates mission prep** for embedded telemetry systems.

## Tech
Python · CircuitPython · Requests · BeautifulSoup · Regex

## Usage
```bash
python generate_setup.py
```
- Enter sensor names (e.g. adafruit_bme280)
- Select attributes for telemetry
- Repeat for multiple sensors if needed

Requires a firmware template named `pico_template.py` in the project root
containing the following markers:
```bash
# START EDITS
# END EDITS
```

## Output
### code.py with:
- Sensor initialization
- Getter functions
- Unified telemetry list

## Context
Built for a university mission-support telemetry workflow to automate embedded sensor configuration.



