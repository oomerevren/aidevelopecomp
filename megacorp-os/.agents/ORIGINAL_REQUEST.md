# Original User Request

## Initial Request — 2026-07-16T11:22:24Z

Geliştirilen megacorp-os projesindeki güvenlik (RCE komut çalıştırma), yama yapma kırılganlığı ve yüksek token tüketimi/maliyet sorunlarını çözecek mimari iyileştirmelerin yapılması.

Working directory: c:/Users/ömer/Pictures/Yeni klasör/megacorp-os
Integrity mode: development

## Requirements

### R1. Docker Tabanlı İzole Komut Çalıştırma (Docker Sandboxing)
Ajanlar tarafından üretilen komutların doğrudan ana makinede çalışmasını engellemek amacıyla `os/tools.py` dosyasındaki `run_cmd` fonksiyonunun Docker konteyneri içinde çalışacak şekilde güncellenmesi.
- Konteyner, internet erişimine sahip olmalıdır (kütüphane kurulumu, API sorguları vb. için esneklik sağlanması adına).
- Host dosya sistemi üzerindeki proje dizini (`projects/<pid>`) Docker konteynerine güvenli bir şekilde bağlanmalı (volume mount), ancak konteyner dışındaki host dosyalarına erişim engellenmelidir.

### R2. Akıllı Yama (Patching) İyileştirmesi
`os/tools.py` içerisindeki `apply_patches` fonksiyonunun kararlılığının artırılması.
- Yama eşleştirme başarısız olduğunda kodun doğrudan dosya sonuna körü körüne eklenmesi engellenmelidir.
- Daha esnek string eşleştirme (regex, boşluk duyarsız eşleştirme veya diff tabanlı yama araçları) kullanılmalı veya başarısızlık durumunda hata fırlatıp self-healing döngüsünü doğru şekilde bilgilendirmelidir.

### R3. Dinamik Maliyet ve Token Optimizasyonu
Ajanların paralel çalışma sayılarını ve LLM bütçelerini kontrol eden bir optimizasyon mekanizmasının eklenmesi.
- Görevin önem derecesine/tipine göre paralel ajan sayılarının dinamik ayarlanması sağlanmalı.
- Belirli limitler (token ve USD bazlı günlük veya proje bazlı bütçe limitleri) aşıldığında veya kritik eşiğe gelindiğinde sistemin uyarı vermesi veya throttling yapması sağlanmalı.

## Acceptance Criteria

### Security (R1 Verification)
- [ ] `os/tools.py` altındaki `run_cmd` fonksiyonu komutları Docker üzerinde çalıştırır.
- [ ] Çalıştırılan komutlar Docker konteyneri dışındaki host dosyalarına (örneğin C:\Windows veya kullanıcının diğer dizinlerine) doğrudan erişemez.
- [ ] Konteynerin internet erişimi (ping/curl ile) aktiftir.

### Reliability (R2 Verification)
- [ ] Yama eşleşmediğinde, kodun doğrudan dosya sonuna eklenip derleme hatalarına neden olma davranışı düzeltilmiştir; yama başarısızlığı durumunda temiz bir hata raporlanır.

### Cost Control (R3 Verification)
- [ ] Proje veya günlük bazlı bütçe limiti tanımlanabilir durumdadır ve limit aşıldığında sistem yeni görev çalıştırmayı engeller veya uyarı üretir.
