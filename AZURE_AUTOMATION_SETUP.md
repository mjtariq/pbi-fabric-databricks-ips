# Azure Automation Setup Guide

Complete guide to set up the Power BI/Fabric IP updater as an Azure Automation Runbook.

## Prerequisites

- Azure subscription with appropriate permissions
- Azure CLI or Azure PowerShell module installed
- Databricks workspace with Premium plan
- Databricks Personal Access Token

## Step 1: Create Automation Account

```powershell
$resourceGroup = "your-resource-group"
$automationAccountName = "automation-pbi-fabric"
$location = "East US"

New-AzAutomationAccount `
  -ResourceGroupName $resourceGroup `
  -Name $automationAccountName `
  -Location $location
```

## Step 2: Store Credentials as Encrypted Variables

```powershell
$automationAccount = Get-AzAutomationAccount `
  -ResourceGroupName $resourceGroup `
  -Name $automationAccountName

# Create Databricks Host variable
New-AzAutomationVariable `
  -ResourceGroupName $resourceGroup `
  -AutomationAccountName $automationAccountName `
  -Name "DATABRICKS_HOST" `
  -Value "https://adb-12345.azuredatabricks.net" `
  -Encrypted $false

# Create Databricks Token as encrypted variable
New-AzAutomationVariable `
  -ResourceGroupName $resourceGroup `
  -AutomationAccountName $automationAccountName `
  -Name "DATABRICKS_TOKEN" `
  -Value "your-databricks-pat-token" `
  -Encrypted $true

# Create IP List Label variable
New-AzAutomationVariable `
  -ResourceGroupName $resourceGroup `
  -AutomationAccountName $automationAccountName `
  -Name "DATABRICKS_IP_LIST_LABEL" `
  -Value "PowerBI-Fabric" `
  -Encrypted $false
```

## Step 3: Create Python Runbook

```powershell
New-AzAutomationRunbook `
  -ResourceGroupName $resourceGroup `
  -AutomationAccountName $automationAccountName `
  -Name "Update-DatabricksIPList" `
  -Type "Python3" `
  -Runtime "Python3.10"
```

## Step 4: Import Runbook Content

1. Get the Python script content from `import_requests.py`
2. In Azure Portal:
   - Go to **Automation Account** → **Runbooks**
   - Select **Update-DatabricksIPList**
   - Click **Edit** 
   - Paste the script content
   - Click **Save** then **Publish**

Or via PowerShell:

```powershell
Import-AzAutomationRunbook `
  -Path "C:\path\to\import_requests.py" `
  -ResourceGroupName $resourceGroup `
  -AutomationAccountName $automationAccountName `
  -Type "Python3" `
  -Published
```

## Step 5: Create Schedule

```powershell
# Create daily schedule at 3 AM
$schedule = New-AzAutomationSchedule `
  -ResourceGroupName $resourceGroup `
  -AutomationAccountName $automationAccountName `
  -Name "DailyPowerBIIPUpdate" `
  -StartTime (Get-Date).AddDays(1).Date.AddHours(3) `
  -Frequency "Day" `
  -DayInterval 1

# Link runbook to schedule
Register-AzAutomationScheduledRunbook `
  -ResourceGroupName $resourceGroup `
  -AutomationAccountName $automationAccountName `
  -RunbookName "Update-DatabricksIPList" `
  -ScheduleName "DailyPowerBIIPUpdate"
```

## Step 6: Test the Runbook

```powershell
# Start the runbook manually
$job = Start-AzAutomationRunbook `
  -ResourceGroupName $resourceGroup `
  -AutomationAccountName $automationAccountName `
  -Name "Update-DatabricksIPList"

# Check job status
Get-AzAutomationJob `
  -ResourceGroupName $resourceGroup `
  -AutomationAccountName $automationAccountName `
  -Id $job.JobId

# View job output
Get-AzAutomationJobOutput `
  -ResourceGroupName $resourceGroup `
  -AutomationAccountName $automationAccountName `
  -Id $job.JobId
```

## Step 7: Monitor Runbook Executions

```powershell
# Get all job executions in last 7 days
Get-AzAutomationJob `
  -ResourceGroupName $resourceGroup `
  -AutomationAccountName $automationAccountName `
  -StartTime (Get-Date).AddDays(-7) | Select-Object JobId, Status, StartTime, EndTime
```

## Troubleshooting

### Runbook fails with "module not found"

**Issue:** Python `requests` module not available

**Solution:**
1. Go to **Automation Account** → **Update Modules** 
2. Click **Update Azure Modules**
3. Wait for completion
4. Manually import `requests` module via PowerShell:

```powershell
New-AzAutomationModule `
  -ResourceGroupName $resourceGroup `
  -AutomationAccountName $automationAccountName `
  -AzureModuleClass "PyModule" `
  -AzureModuleName "requests"
```

### Runbook fails to authenticate to Databricks

**Issue:** Token not accessible

**Solution:**
- Verify `DATABRICKS_TOKEN` variable is encrypted
- Check variable exists in Automation Account
- Ensure runbook has correct variable names

### Runbook times out

**Issue:** Execution exceeds time limit

**Solution:**
- Default timeout is 3 hours for Automation runbooks
- Check for network connectivity issues
- Verify Microsoft download page is accessible

## Scaling to Multiple Workspaces

To run the same script for multiple Databricks workspaces:

```powershell
# Create separate variables for each workspace
New-AzAutomationVariable `
  -ResourceGroupName $resourceGroup `
  -AutomationAccountName $automationAccountName `
  -Name "DATABRICKS_HOST_PROD" `
  -Value "https://adb-prod.azuredatabricks.net" `
  -Encrypted $false

New-AzAutomationVariable `
  -ResourceGroupName $resourceGroup `
  -AutomationAccountName $automationAccountName `
  -Name "DATABRICKS_TOKEN_PROD" `
  -Value "token-prod" `
  -Encrypted $true

# Create separate runbooks or add logic to loop through workspaces
```

## Cleanup

To remove the automation setup:

```powershell
# Remove schedule
Remove-AzAutomationSchedule `
  -ResourceGroupName $resourceGroup `
  -AutomationAccountName $automationAccountName `
  -Name "DailyPowerBIIPUpdate" `
  -Force

# Remove runbook
Remove-AzAutomationRunbook `
  -ResourceGroupName $resourceGroup `
  -AutomationAccountName $automationAccountName `
  -Name "Update-DatabricksIPList" `
  -Force

# Remove Automation Account
Remove-AzAutomationAccount `
  -ResourceGroupName $resourceGroup `
  -Name $automationAccountName `
  -Force
```

## Related Documentation

- [Azure Automation Python Runbooks](https://learn.microsoft.com/en-us/azure/automation/learn/python-runbooks)
- [Databricks API Authentication](https://docs.databricks.com/api/authentication)
- [Azure Automation Scheduling](https://learn.microsoft.com/en-us/azure/automation/shared-resources/schedules)
