# Универсальный MCP-раннер. Использование (dot-source в той же команде):
#   . C:\Users\trana\AppData\Local\Temp\opencode\mcp.ps1; Mcp '<toolset>' '<tool>' '<json>'
#   Mcp ... -Filter 'Remove|Branch'   — оставить только строки вывода по регэкспу
$script:McpUri = 'http://localhost:8000/mcp'
$script:McpSessFile = 'C:\Users\trana\AppData\Local\Temp\opencode\mcp_session.txt'
$script:McpId = 100

function script:Mcp-Init {
  $init = @{jsonrpc='2.0'; id=1; method='initialize'; params=@{protocolVersion='2024-11-05'; capabilities=@{}; clientInfo=@{name='opencode'; version='1.0'}}} | ConvertTo-Json -Depth 5
  $r = Invoke-WebRequest -Uri $script:McpUri -Method Post -ContentType 'application/json' -Body $init -UseBasicParsing
  $sid = $r.Headers['Mcp-Session-Id']
  $sid | Out-File -Encoding utf8 $script:McpSessFile
  Invoke-WebRequest -Uri $script:McpUri -Method Post -ContentType 'application/json' -Body '{"jsonrpc":"2.0","method":"notifications/initialized"}' -Headers @{'Mcp-Session-Id'=$sid} -UseBasicParsing | Out-Null
  return $sid
}

function Mcp([string]$Toolset, [string]$Tool, [string]$Json, [string]$Filter = '') {
  $sid = (Get-Content $script:McpSessFile -First 1).Trim()
  $script:McpId++
  $bodyObj = @{jsonrpc='2.0'; id=$script:McpId; method='tools/call'; params=@{name='call_tool'; arguments=@{toolset_name=$Toolset; tool_name=$Tool; arguments=(ConvertFrom-Json $Json)}}}
  $body = ConvertTo-Json -Depth 10 -InputObject $bodyObj
  try {
    $r = Invoke-WebRequest -Uri $script:McpUri -Method Post -ContentType 'application/json' -Body $body -Headers @{'Mcp-Session-Id'=$sid} -UseBasicParsing
  } catch {
    # сессия протухла → реконнект и повтор (один раз)
    $sid = script:Mcp-Init
    $r = Invoke-WebRequest -Uri $script:McpUri -Method Post -ContentType 'application/json' -Body $body -Headers @{'Mcp-Session-Id'=$sid} -UseBasicParsing
  }
  $obj = ConvertFrom-Json $r.Content
  if ($obj.error) { $sid = script:Mcp-Init; $r = Invoke-WebRequest -Uri $script:McpUri -Method Post -ContentType 'application/json' -Body $body -Headers @{'Mcp-Session-Id'=$sid} -UseBasicParsing; $obj = ConvertFrom-Json $r.Content }
  $c = $obj.result.content
  if ($c -is [array]) { $c = $c[0] }
  if ($obj.result.isError) { return "ERROR: " + $c.text }
  $t = $c.text
  # развернуть {"returnValue":"...\n..."} в читаемые строки
  try { $p = ConvertFrom-Json $t; if ($p.PSobject.Properties.name -contains 'returnValue') { $t = [string]$p.returnValue } } catch {}
  if ($Filter -ne '') { return (($t -split "`r?`n") -match $Filter) -join "`n" }
  return $t
}

function Mcp-BP { param([string]$Tool, [string]$Json, [string]$Filter = '')
  return Mcp 'editor_toolset.toolsets.blueprint.BlueprintTools' $Tool $Json $Filter }
function Mcp-DT { param([string]$Tool, [string]$Json, [string]$Filter = '')
  return Mcp 'editor_toolset.toolsets.data_table.DataTableTools' $Tool $Json $Filter }
function Mcp-AT { param([string]$Tool, [string]$Json, [string]$Filter = '')
  return Mcp 'editor_toolset.toolsets.asset.AssetTools' $Tool $Json $Filter }
