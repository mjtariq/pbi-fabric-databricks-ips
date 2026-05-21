import requests
import json
import os
import subprocess
import sys

# Script: Fetch Azure Service Tags (Public Cloud) JSON and extract Power BI/Fabric-related IPv4 prefixes.
# JSON structure: top-level keys like "changeNumber", "cloud", "values".
# Each item in "values" has:
#   - "name": service tag name (e.g., "PowerBI", "PowerBI.WestEurope")
#   - "properties": includes "region" ("" if global), "addressPrefixes" (list of CIDR strings), etc.
# We target service tags: PowerBI, PowerPlatformInfra, PowerPlatformPlex (common for Power BI/Fabric).
SERVICE_TAGS = ["PowerBI", "PowerPlatformInfra", "PowerPlatformPlex"]

# 1. Download the latest Azure Public Service Tags JSON (official MS download center).
download_page_url = "https://www.microsoft.com/en-us/download/details.aspx?id=56519"
resp = requests.get(download_page_url)
resp.raise_for_status()
page_text = resp.text

# 2. Parse the HTML to find the JSON filename (e.g., "ServiceTags_Public_YYYYMMDD.json").
start_idx = page_text.find("ServiceTags_Public_")
if start_idx == -1:
    raise RuntimeError("Could not find ServiceTags_Public JSON filename on the download page.")
end_idx = page_text.find(".json", start_idx)
if end_idx == -1:
    raise RuntimeError("JSON filename parsing failed.")
json_filename = page_text[start_idx:end_idx + len(".json")].strip()

# Construct the direct download URL using the known base path for this dataset.
base_url = "https://download.microsoft.com/download/7/1/D/71D86715-5596-4529-9B13-DA13A5DE5B63"
json_url = f"{base_url}/{json_filename}"
print(f"Fetching JSON: {json_filename}")
json_resp = requests.get(json_url)
json_resp.raise_for_status()
data = json_resp.json()

# 3. Extract all IPv4 prefixes for the target service tags (global + region-specific entries).
prefixes = []
for entry in data.get("values", []):
    tag_name = entry.get("name", "")
    if any(tag_name == tag or tag_name.startswith(f"{tag}.") for tag in SERVICE_TAGS):
        for prefix in entry.get("properties", {}).get("addressPrefixes", []):
            if ':' in prefix:  # skip IPv6
                continue
            prefixes.append(prefix)
# Deduplicate and sort for consistency.
prefixes = sorted(set(prefixes))

# 4. Compute added and removed prefixes by comparing with previous snapshot.
snapshot_file = "pbi_prefixes.json"
old_prefixes = []
if os.path.exists(snapshot_file):
    try:
        with open(snapshot_file, 'r') as f:
            old_prefixes = json.load(f)
    except json.JSONDecodeError:
        old_prefixes = []
old_set = set(old_prefixes)
new_set = set(prefixes)
added = sorted(new_set - old_set)
removed = sorted(old_set - new_set)

# 5. Save current prefix list for next run.
with open(snapshot_file, 'w') as f:
    json.dump(prefixes, f, indent=2)

# 6. Output summary and delta.
print(f"Total Power BI/Fabric IPv4 prefixes: {len(prefixes)}")
print(f"New prefixes added: {len(added)}")
for ip in added:
    print(f"  + {ip}")
print(f"Prefixes removed: {len(removed)}")
for ip in removed:
    print(f"  - {ip}")

# 7. Update Databricks IP Access List (Optional).
# Set these environment variables or modify directly:
#   DATABRICKS_HOST: e.g., "https://adb-12345.azuredatabricks.net"
#   DATABRICKS_TOKEN: Your Databricks Personal Access Token
#   DATABRICKS_IP_LIST_LABEL: Label for the IP access list (e.g., "PowerBI-Fabric")
#   DATABRICKS_IP_LIST_ID: (optional) List ID if updating existing list; if not set, creates new list

def update_databricks_ip_list(prefixes, added, removed):
    """Update Databricks IP access list with Power BI/Fabric prefixes."""
    databricks_host = os.getenv("DATABRICKS_HOST")
    databricks_token = os.getenv("DATABRICKS_TOKEN")
    list_label = os.getenv("DATABRICKS_IP_LIST_LABEL", "PowerBI-Fabric")
    list_id = os.getenv("DATABRICKS_IP_LIST_ID")
    
    if not databricks_host or not databricks_token:
        print("\n[Databricks] Skipping IP list update: DATABRICKS_HOST or DATABRICKS_TOKEN not set.")
        return
    
    try:
        # Ensure host URL is properly formatted
        if not databricks_host.startswith("https://"):
            databricks_host = f"https://{databricks_host}"
        
        headers = {
            "Authorization": f"Bearer {databricks_token}",
            "Content-Type": "application/json"
        }
        
        # If list_id is not provided, try to find existing list or create new one
        if not list_id:
            # List all IP access lists to find the one with our label
            list_url = f"{databricks_host}/api/2.0/ip-access-lists"
            list_resp = requests.get(list_url, headers=headers)
            list_resp.raise_for_status()
            lists = list_resp.json().get("ip_access_lists", [])
            
            existing_list = next((lst for lst in lists if lst.get("label") == list_label), None)
            if existing_list:
                list_id = existing_list["list_id"]
                print(f"\n[Databricks] Found existing IP access list: {list_label} (ID: {list_id})")
            else:
                print(f"\n[Databricks] Creating new IP access list: {list_label}")
                # Create new allow list
                create_url = f"{databricks_host}/api/2.0/ip-access-lists"
                create_payload = {
                    "label": list_label,
                    "list_type": "ALLOW",
                    "ip_addresses": prefixes
                }
                create_resp = requests.post(create_url, headers=headers, json=create_payload)
                create_resp.raise_for_status()
                list_id = create_resp.json()["list_id"]
                print(f"[Databricks] Created IP access list (ID: {list_id})")
                print(f"[Databricks] Added {len(prefixes)} IP prefixes")
                return
        
        # Update existing list with new prefixes
        if list_id:
            update_url = f"{databricks_host}/api/2.0/ip-access-lists/{list_id}"
            update_payload = {
                "ip_addresses": prefixes
            }
            update_resp = requests.put(update_url, headers=headers, json=update_payload)
            update_resp.raise_for_status()
            print(f"\n[Databricks] Updated IP access list (ID: {list_id})")
            print(f"[Databricks] Total IPs in list: {len(prefixes)}")
            if added:
                print(f"[Databricks] Added {len(added)} new prefixes")
            if removed:
                print(f"[Databricks] Removed {len(removed)} prefixes")
    
    except requests.exceptions.RequestException as e:
        print(f"\n[Databricks] Error updating IP access list: {e}")
        if hasattr(e.response, 'text'):
            print(f"[Databricks] Response: {e.response.text}")

# Call Databricks update if any changes were detected or on first run
if added or removed or not os.path.exists(snapshot_file):
    update_databricks_ip_list(prefixes, added, removed)
else:
    print("\n[Databricks] No changes detected; skipping IP list update.")
