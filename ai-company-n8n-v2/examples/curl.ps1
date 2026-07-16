# Örnek kurucu isteği gönderir
$URL = "http://127.0.0.1:5678/webhook/founder"
$RequestBody = @{
    "message" = "Sirketimizin SaaS urunune, kullanicilarin yukledikleri 100 sayfalik PDF sozlesmeleri 10 saniye icinde ozetleyen, kritik maddeleri (ceza maddeleri, fesih kosullari, gizlilik yukumlulukleri) otomatik isaretleyen bir AI Ozetleme Modulu eklemek istiyorum. Pro kullanicilar sinirsiz, ucretsiz kullanicilar ayda 5 dokuman hakki olsun. Modul web ve iOS/Android'de calissin. 4 haftada production'da olsun, GDPR uyumlu olsun. Pazarlama ekibi lansman gunu itibariyle duyuru yapabilsin, satis ekibi enterprise demo verebilsin."
    "context" = "yeni AI ozelligi - PDF ozetleme"
    "priority" = "high"
} | ConvertTo-Json -Depth 5

Write-Host "POST $URL`nRequest Body:`n$RequestBody`n"

try {
    $Response = Invoke-RestMethod -Uri $URL -Method Post -Body $RequestBody -ContentType "application/json"
    Write-Host "`nResponse:`n"
    $Response | ConvertTo-Json -Depth 10 | Write-Host
}
catch {
    Write-Host "`nError: $_" -ForegroundColor Red
}