import requests
from bs4 import BeautifulSoup
import re
from collections import defaultdict

def clean_user_input(name: str) -> str:
    return re.sub(r"[\s_-]+", "", name.strip().lower())


all_modified_code = []

while True:
    raw_name = input("Enter sensor to fetch (or 'q' to finish): ").strip()
    if raw_name.lower() in ("q", "quit", "exit", "done"):
        break  

    sensor_name = clean_user_input(raw_name)
    prefix = sensor_name[:3] 

    url = f"https://docs.circuitpython.org/projects/{sensor_name}/en/latest/"

    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"Error fetching the page: {e}")
        continue

    print(f"Fetched documentation for {sensor_name} from {url}")

    soup = BeautifulSoup(response.text, 'html.parser')

    usage_header = None
    getters = None

    # find Usage header
    for h in soup.find_all(["h1", "h2", "h3", "h4"]):
        if h.get_text(strip=True).lower() == "usage":
            usage_header = h
            break

    if not usage_header:
        for h in soup.find_all(["h1", "h2", "h3", "h4"]):
            if "usage" in h.get_text(strip=True).lower():
                usage_header = h
                break

    # find getters root <li>
    for li in soup.find_all("li"):
        classes = li.get("class", [])
        if "toctree-l3" in classes:
            getters = li
            break

    if not usage_header:
        print("No 'Usage' section found.")

    code_chunks = []

    constructor_found = False

    if usage_header:
        for sib in usage_header.find_all_next():
            if sib.name in ["h1", "h2", "h3", "h4"]:
                break
            if sib.name in ["pre", "code"]:
                txt = sib.get_text().replace("\r", "").strip()
                if not txt:
                    continue

                for line in txt.splitlines():
                    line = line.strip()
                    if not line:
                        continue

                    code_chunks.append(line)

                   
                    if re.search(r"=\s*adafruit_", line):
                        constructor_found = True
                        break

            if constructor_found:
                break


    if getters:
        candidate_names = []

        for sib in getters.find_all_next():
            if sib.name in ["h1", "h2", "h3", "h4"]:
                break

            
            if sib.name == "li" and "toctree-l3" in sib.get("class", []):
                link = sib.find("a")
                txt = link.get_text(strip=True) if link else sib.get_text(strip=True)

                if "(" in txt or ")" in txt:
                    continue

                if txt:
                    attr = txt.split(".")[-1]
                    if attr not in candidate_names:
                        candidate_names.append(attr)

        print("\nAvailable getters:")
        for i, name in enumerate(candidate_names, start=1):
            print(f"{i}. {name}")

        choice = input("\nEnter numbers separated by commas (or 'all' for all): ").strip().lower()

        if choice == "all":
            selected = candidate_names
        else:
            try:
                indexes = [int(x.strip()) - 1 for x in choice.split(",") if x.strip().isdigit()]
                selected = [candidate_names[i] for i in indexes if 0 <= i < len(candidate_names)]
            except ValueError:
                selected = []

        for attr in selected:
            func_name = f"get_{prefix}_{attr.replace('.', '_')}"
            code = f"def {func_name}():\n    return {prefix}.{attr}\n"
            code_chunks.append(code)

  
    seen = set()
    clean_code = []
    for block in code_chunks:
        if block not in seen:
            seen.add(block)
            clean_code.append(block)

   
    expanded = []
    for block in clean_code:
        for line in block.splitlines():
            line = line.strip()
            if line:
                expanded.append(line)
    clean_code = expanded

  
    modified_code = []
    for line in clean_code:
        if "board.I2C()" in line:
            scl = input("Enter SCL pin (default board.SCL): ") or "board.SCL"
            sda = input("Enter SDA pin (default board.SDA): ") or "board.SDA"
            
            line = f"{prefix}i2c = busio.I2C(board.GP{scl}, board.GP{sda})"

        
        match = re.match(r"(\w+)\s*=\s*(adafruit_[\w\.]+\(.*\))", line)
        if match:
            var_name = match.group(1)
            rhs = match.group(2)
            rhs = re.sub(r"\bi2c\b", f"{prefix}i2c", rhs)
            line = f"{prefix} = {rhs}"

        
        line = re.sub(r"\bsensor\b", prefix, line)
        line = re.sub(r"\bi2c\b", f"{prefix}i2c", line)

        modified_code.append(line)

    
    all_modified_code.extend(modified_code)

    again = input("\nAdd another sensor? (y/n): ").strip().lower()
    if again not in ("y", "yes"):
        break


imports = []
getters = []             
main_setup_lines = []

current_getter = None     

for line in all_modified_code:

    
    if line.startswith("import "):
        if line not in imports:
            imports.append(line)
        continue

    if line.startswith("def get_"):
        current_getter = [line]   
        getters.append(current_getter)
        continue

    if current_getter is not None:
        current_getter.append("    " + line)
        if line.startswith("return"):
            current_getter = None
        continue

    main_setup_lines.append(line)

sensor_labels = defaultdict(list)  
all_getter_funcs = []              

for getter_block in getters:
    header = getter_block[0].strip()  
    m = re.match(r"def\s+(get_(\w+)_(\w+))\s*\(", header)
    if not m:
        continue

    full_name, prefix, attr = m.groups()
    sensor_labels[prefix].append(f"{prefix} {attr}")  
    all_getter_funcs.append(full_name)       

# BUILD THE FINAL BLOCK TO INSERT INTO TEMPLATE

final_block = ""

for imp in imports:
    final_block += imp + "\n"
final_block += "\n"

for getter_block in getters:
    for gl in getter_block:
        final_block += gl + "\n"
    final_block += "\n"

final_block += "def main():\n\n"

for line in main_setup_lines:
    final_block += "    " + line + "\n"

final_block += "\n"

for prefix, labels in sensor_labels.items():
    for i, label in enumerate(labels, start=1):
        final_block += f'    info_{prefix}{i} = "time\\t{label}"\n'

if all_getter_funcs:
    func_list_str = ", ".join(all_getter_funcs)
    final_block += f"    sensList = [{func_list_str}]\n"

final_block += "\n"

# INJECT INTO TEMPLATE

TEMPLATE_PATH = "pico_template.py"
OUTPUT_PATH = "code.py"              

with open(TEMPLATE_PATH, "r") as f:
    template = f.read()

start_marker = "# START EDITS"
end_marker   = "# END EDITS"

try:
    start_idx = template.index(start_marker) + len(start_marker)
    end_idx   = template.index(end_marker)
except ValueError:
    raise SystemExit("ERROR: Template missing START/END EDITS markers")

before = template[:start_idx]
after  = template[end_idx:]

final_text = before + "\n\n" + final_block + "\n" + after

with open(OUTPUT_PATH, "w") as f:
    f.write(final_text)

print(f"\nGenerated firmware written to {OUTPUT_PATH}")
