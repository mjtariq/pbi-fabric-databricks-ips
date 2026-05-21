# Power BI/Fabric IP Access List Updater for Databricks

Automatically sync Power BI and Azure Fabric service IPs with your Databricks workspace IP access lists. This tool fetches Azure's official Service Tags, tracks IP changes, and updates Databricks IP access lists automatically.

## Overview

This solution keeps your Databricks IP firewall rules in sync with Microsoft's Power BI and Fabric infrastructure. It:

- **Fetches** the latest Azure Service Tags from Microsoft's download center
- **Extracts** Power BI and Fabric-related IPv4 addresses
- **Tracks** added/removed IPs from previous runs
- **Updates** Databricks IP access lists automatically
- **Runs on schedule** via Azure Automation or locally

## Features

✅ Automatic IP discovery from official Microsoft Service Tags  
✅ Change detection (reports added/removed IPs)  
✅ Databricks IP access list creation and updates  
✅ Azure Automation Runbook integration  
✅ Scheduled execution (daily/weekly/custom)  
✅ Logging and error handling  
✅ No manual IP list maintenance required  

## Prerequisites

### For Local Execution
- Python 3.7+
- `requests` library
- Databricks workspace with Premium plan (required for IP access lists)
- Databricks Personal Access Token (PAT)

### For Azure Automation
- Azure subscription
- Azure Automation Account
- Python 3.10 runtime
- Same Databricks prerequisites as above

## Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/pbi-fabric-databricks-ips.git
cd pbi-fabric-databricks-ips
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Get Your Databricks PAT Token

1. Open your Databricks workspace
2. Go to **Settings** → **User Settings** → **Developer** → **Personal Access Tokens**
3. Click **Generate New Token**
4. Copy the token (save it securely)

### 4. Configure Environment Variables

**Windows (PowerShell):**
```powershell
$env:DATABRICKS_HOST = "https://adb-12345.azuredatabricks.net"
$env:DATABRICKS_TOKEN = "dapi1234567890abcdef"
$env:DATABRICKS_IP_LIST_LABEL = "PowerBI-Fabric"
```

**Linux/Mac (Bash):**
```bash
export DATABRICKS_HOST="https://adb-12345.azuredatabricks.net"
export DATABRICKS_TOKEN="dapi1234567890abcdef"
export DATABRICKS_IP_LIST_LABEL="PowerBI-Fabric"
```

**Or create a `.env` file:**
```
DATABRICKS_HOST=https://adb-12345.azuredatabricks.net
DATABRICKS_TOKEN=dapi1234567890abcdef
DATABRICKS_IP_LIST_LABEL=PowerBI-Fabric
```

### 5. Run the Script

```bash
python import_requests.py
```

**Expected Output:**
```
Fetching JSON: ServiceTags_Public_20260521.json
Total Power BI/Fabric IPv4 prefixes: 142
New prefixes added: 3
  + 13.107.42.0/24
  + 40.84.146.0/24
  + 104.46.25.0/24
Prefixes removed: 0

[Databricks] Found existing IP access list: PowerBI-Fabric (ID: abc123)
[Databricks] Updated IP access list (ID: abc123)
[Databricks] Total IPs in list: 142
[Databricks] Added 3 new prefixes
```

## How It Works

### Workflow

1. **Fetch Azure Service Tags** - Downloads latest JSON from Microsoft's download center
2. **Extract Power BI/Fabric IPs** - Filters for relevant service tags and extracts IPv4 ranges
3. **Compare with Previous Snapshot** - Detects additions and removals
4. **Update Databricks IP Access List** - Creates new or updates existing list
5. **Save Snapshot** - Stores current list for next run comparison

### Service Tags Tracked

- **PowerBI** - Core Power BI service
- **PowerPlatformInfra** - Power Platform infrastructure  
- **PowerPlatformPlex** - Power Platform Plex

## Scheduling

### Windows Task Scheduler

```powershell
$action = New-ScheduledTaskAction -Execute "python" `
  -Argument "C:\path\to\import_requests.py"
$trigger = New-ScheduledTaskTrigger -Daily -At 3:00AM
Register-ScheduledTask -TaskName "UpdateDatabricksIPs" `
  -Action $action -Trigger $trigger
```

### Linux/Mac Cron

```bash
# Daily at 3 AM
0 3 * * * cd /path/to/repo && python import_requests.py
```

### Azure Automation

See [AZURE_AUTOMATION_SETUP.md](./AZURE_AUTOMATION_SETUP.md) for detailed instructions.

## Troubleshooting

### Script fails to connect to Databricks

**Issue:** `Error updating IP access list: 401 Unauthorized`

**Solution:**
- Verify `DATABRICKS_TOKEN` is correct and not expired
- Regenerate PAT token if needed
- Ensure `DATABRICKS_HOST` includes `https://`

### Service Tags download fails

**Issue:** `Error fetching download page: Connection timeout`

**Solution:**
- Check internet connectivity
- Verify Microsoft's download page is accessible: https://www.microsoft.com/en-us/download/details.aspx?id=56519

### IP access list not updating

**Issue:** Script runs successfully but IPs aren't updated in Databricks

**Solution:**
- Verify workspace has Premium plan (IP access lists require Premium)
- Check IP access lists feature is enabled:
  ```bash
  databricks workspace-conf get-status enableIpAccessLists
  ```
- Enable if needed:
  ```bash
  databricks workspace-conf set-status --json '{"enableIpAccessLists": "true"}'
  ```

### Azure Automation runbook errors

**Issue:** Runbook fails with "module not found"

**Solution:**
- Ensure Python 3.10 runtime is selected
- Import the `requests` module
- Check job output for detailed error messages

## Configuration Options

### Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DATABRICKS_HOST` | Yes | - | Databricks workspace URL (e.g., https://adb-12345.azuredatabricks.net) |
| `DATABRICKS_TOKEN` | Yes | - | Databricks Personal Access Token |
| `DATABRICKS_IP_LIST_LABEL` | No | PowerBI-Fabric | Label for the IP access list in Databricks |
| `DATABRICKS_IP_LIST_ID` | No | - | Optional: List ID if updating existing list |

## API Reference

### Databricks IP Access Lists

**List IP access lists:**
```bash
databricks ip-access-lists list
```

**Create list:**
```bash
databricks ip-access-lists create --json '{
  "label": "PowerBI-Fabric",
  "list_type": "ALLOW",
  "ip_addresses": ["1.1.1.0/24"]
}'
```

**Update list:**
```bash
databricks ip-access-lists update <list-id> --json '{
  "ip_addresses": ["1.1.1.0/24", "2.2.2.0/24"]
}'
```

See [Databricks IP Access Lists API Docs](https://docs.databricks.com/api/azure/workspace/ipaccesslists)

## Security Best Practices

⚠️ **Never commit secrets to Git:**
- Store `DATABRICKS_TOKEN` in environment variables or Azure Automation
- Use `.gitignore` to exclude `.env` files
- Regenerate tokens periodically
- Use separate tokens for dev/prod environments

**In Azure Automation:**
- Store tokens as encrypted variables
- Use managed identity when possible
- Restrict runbook permissions to necessary resources

## Performance

- **Execution time:** ~5-10 seconds
- **Azure Service Tags file size:** ~2-5 MB
- **IP count:** Typically 100-150 Power BI/Fabric IPs
- **API calls:** 2-3 calls to Databricks API per run

## Contributing

Contributions welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## Issues & Support

Found a bug or have a question?

- **Report bugs:** [GitHub Issues](https://github.com/yourusername/pbi-fabric-databricks-ips/issues)
- **Discussions:** [GitHub Discussions](https://github.com/yourusername/pbi-fabric-databricks-ips/discussions)

## License

This project is licensed under the MIT License - see [LICENSE](./LICENSE) file for details.

## Changelog

### v1.0.0 (2026-05-21)
- Initial release
- Support for Power BI, PowerPlatformInfra, and PowerPlatformPlex service tags
- Databricks IP access list creation and updates
- Azure Automation runbook support
- Change tracking and reporting

## Related Resources

- [Azure Service Tags Documentation](https://learn.microsoft.com/en-us/azure/virtual-network/service-tags-overview)
- [Databricks IP Access Lists](https://learn.microsoft.com/en-us/azure/databricks/security/network/front-end/ip-access-list-workspace)
- [Azure Automation Documentation](https://learn.microsoft.com/en-us/azure/automation/)
- [Power BI Network Connectivity](https://learn.microsoft.com/en-us/power-bi/admin/service-admin-premium-multi-geo)

## Disclaimer

This tool is provided as-is. While it fetches data from official Microsoft sources, ensure you:
- Test in non-production environments first
- Monitor Databricks firewall changes
- Maintain backups of IP access list configurations
- Understand the implications of IP-based access controls

---

**Last Updated:** May 21, 2026  
**Maintainer:** Your Name/Organization
