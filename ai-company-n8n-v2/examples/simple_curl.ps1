$URL = "http://127.0.0.1:5678/webhook/founder"
$RequestBody = Get-Content -Path "$PSScriptRoot\simple_request.json" -Raw | ConvertFrom-Json | ConvertTo-Json -Depth 10

Write-Host "POST $URL`nRequest Body:`n$RequestBody`n"

try {
    $Response = Invoke-RestMethod -Uri $URL -Method Post -Body $RequestBody -ContentType "application/json"
    Write-Host "`nResponse:`n"
    $Response | ConvertTo-Json -Depth 10 | Write-Host
    
    # Çıktıyı dosyaya kaydet
    $OutputFile = "$PSScriptRoot\..\projects\simple_demo_output.json"
    $Response | ConvertTo-Json -Depth 10 | Out-File -FilePath $OutputFile -Encoding utf8
    Write-Host "`nÇıktı dosyası kaydedildi: $OutputFile"
}
catch {
    Write-Host "`nError: $_" -ForegroundColor Red
}