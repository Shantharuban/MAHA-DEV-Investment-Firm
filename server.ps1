# ─────────────────────────────────────
#  MAHA DEV Investment — Web Server
#  Hosts dashboard.html + data.json
#  Open browser at http://localhost:8080
# ─────────────────────────────────────

$port = 8080
$root = $PSScriptRoot

Write-Host ""
Write-Host "============================================" -ForegroundColor Yellow
Write-Host "   MAHA DEV Investment - Live Server" -ForegroundColor Yellow
Write-Host "============================================" -ForegroundColor Yellow
Write-Host ""
Write-Host "  Serving files from: $root" -ForegroundColor Gray
Write-Host ""

# Check if dashboard.html exists
if (-not (Test-Path "$root\dashboard.html")) {
    Write-Host "  ERROR: dashboard.html not found in $root" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit
}

# Get local IP for sharing with investors
try {
    $localIP = (Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -notlike "127.*" -and $_.IPAddress -notlike "169.*" } | Select-Object -First 1).IPAddress
} catch {
    $localIP = "YOUR-PC-IP"
}

$listener = New-Object System.Net.HttpListener
$listener.Prefixes.Add("http://+:$port/")

try {
    $listener.Start()
} catch {
    Write-Host "  ERROR: Could not start server on port $port" -ForegroundColor Red
    Write-Host "  Try running PowerShell as Administrator" -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit
}

Write-Host "  ✅ Server is RUNNING!" -ForegroundColor Green
Write-Host ""
Write-Host "  Local Access   : http://localhost:$port/dashboard.html" -ForegroundColor Cyan
Write-Host "  Network Access : http://${localIP}:$port/dashboard.html" -ForegroundColor Cyan
Write-Host ""
Write-Host "  Share the Network link with your investors" -ForegroundColor Yellow
Write-Host ""
Write-Host "  Press Ctrl+C to stop the server" -ForegroundColor Gray
Write-Host "============================================" -ForegroundColor Yellow
Write-Host ""

# Open browser automatically
Start-Process "http://localhost:$port/dashboard.html"

# MIME types
$mime = @{
    ".html" = "text/html; charset=utf-8"
    ".json" = "application/json"
    ".css"  = "text/css"
    ".js"   = "application/javascript"
    ".png"  = "image/png"
    ".jpg"  = "image/jpeg"
    ".ico"  = "image/x-icon"
    ".svg"  = "image/svg+xml"
}

while ($listener.IsListening) {
    try {
        $context  = $listener.GetContext()
        $request  = $context.Request
        $response = $context.Response

        # CORS headers (allow all)
        $response.Headers.Add("Access-Control-Allow-Origin", "*")
        $response.Headers.Add("Cache-Control", "no-cache, no-store, must-revalidate")

        $localPath = $request.Url.LocalPath.TrimStart('/')
        if ($localPath -eq "" -or $localPath -eq "/") { $localPath = "dashboard.html" }

        $filePath = Join-Path $root $localPath

        if (Test-Path $filePath -PathType Leaf) {
            $ext = [System.IO.Path]::GetExtension($filePath).ToLower()
            $response.ContentType = if ($mime[$ext]) { $mime[$ext] } else { "application/octet-stream" }

            $bytes = [System.IO.File]::ReadAllBytes($filePath)
            $response.ContentLength64 = $bytes.Length
            $response.OutputStream.Write($bytes, 0, $bytes.Length)

            $method = $request.HttpMethod
            $url    = $request.Url.LocalPath
            Write-Host "  [$(Get-Date -Format 'HH:mm:ss')] $method $url" -ForegroundColor DarkGray
        } else {
            $response.StatusCode = 404
            $bytes = [System.Text.Encoding]::UTF8.GetBytes("404 - Not Found")
            $response.ContentLength64 = $bytes.Length
            $response.OutputStream.Write($bytes, 0, $bytes.Length)
        }

        $response.OutputStream.Close()

    } catch [System.Net.HttpListenerException] {
        break
    } catch {
        Write-Host "  Request error: $_" -ForegroundColor Red
    }
}

$listener.Stop()
Write-Host ""
Write-Host "  Server stopped." -ForegroundColor Gray
