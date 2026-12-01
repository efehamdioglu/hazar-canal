# Hazar Canal sitesi: kullanım kılavuzu

Bu kılavuz, siteyi yazılım bilmeden güncellemek içindir.

## Düzenleme ekranına giriş

1. Tarayıcıda sitenin adresinin sonuna `/admin` yazın. Örnek: `https://hazarcanal.com/admin`
2. GitHub hesabınızla giriş yapın.
3. Solda iki bölüm görürsünüz: **Parfümler** ve **Site**.

Bir şeyi değiştirdikten sonra sağ üstteki **Kaydet**'e basın. Site bir iki dakika içinde
kendiliğinden güncellenir; başka bir şey yapmanız gerekmez.

## Sık yapılan işler

**Bir metni değiştirmek**
Parfümle ilgiliyse *Parfümler*'den parfümü açın. Menü, düğme, ana sayfa yazısı gibi genel bir
metinse *Site > Site metinleri*'ni açın. Her alanın başlığı, o metnin şu anki Türkçesidir;
aradığınızı oradan tanırsınız.

**Yeni parfüm eklemek**
*Parfümler > Yeni Parfüm*. Zorunlu olan yalnızca addır. İyi görünmesi için şunları doldurun:
ad, tür, renk, sahne fotoğrafı, slogan, notalar ve en az bir satın alma bağlantısı.
Kaydettiğinizde parfüm koleksiyon listesine, menüye ve kendi sayfasına sekiz dilde eklenir.

**Bir parfümü kaldırmak**
Parfümü açın, sağ üstteki menüden *Sil*'i seçin.

**Sırayı değiştirmek**
Her parfümün *Sıra* alanı vardır. Küçük sayı listede önce gelir.

**Fotoğraf ya da film değiştirmek**
İlgili alana tıklayıp yeni dosyayı yükleyin. Fotoğrafları olduğu gibi yükleyebilirsiniz; site
büyük görselleri kendisi küçültür. Filmler kısa, sessiz ve 25 MB altında olmalı; her filmle
birlikte bir kapak görseli de yükleyin.

**Satın alma bağlantısını değiştirmek**
Parfümü açın; *iyzico*, *Shopier* ve *Etsy* alanlarını güncelleyin. Fiyat sitede yazmaz;
fiyatı her zamanki gibi iyzico, Shopier ya da Etsy'de değiştirirsiniz.

**Ana sayfanın tepesindeki parfümü ya da filmleri değiştirmek**
*Site > Ayarlar*.

## Diller

Her alanın üstünde dil sekmeleri vardır. **Türkçeyi doldurmanız yeterlidir.** Bir dil boş
bırakılırsa o dilde Türkçesi gösterilir; site bozulmaz. Çeviriyi sonradan aynı ekrandan
ekleyebilirsiniz.

Türkçe sayfalar iyzico ve Shopier'i, diğer diller Etsy'yi gösterir. Etsy bağlantısı boşsa
yabancı dillerde de Shopier kullanılır.

## Bilmeniz gereken sınırlar

- **Tasarım sabittir.** Bu ekrandan içerik değişir; sayfanın düzeni, yazı tipleri ve renk
  düzeni değişmez. Bunlar için bir yazılımcı gerekir.
- **Kişilik testi beş parfüme bağlıdır** (Atlas, Devil, Barbaros, Şahmaran, Arora). Soruların
  ve şıkların yazısını değiştirebilirsiniz, ama sayılarını değiştirmeyin. Yeni eklenen bir
  parfüm teste kendiliğinden girmez.
- **Yeni dil eklemek** bu ekrandan yapılamaz.
- **Geri alma:** Her kayıt GitHub'da saklanır. Yanlış bir şey kaydettiyseniz eski hali
  kaybolmaz; alanı düzeltip yeniden kaydetmeniz yeterlidir.

## Bir şey ters giderse

Kaydettikten beş dakika sonra site hâlâ değişmediyse GitHub'da deponun **Actions** sekmesine
bakın. Kırmızı bir işaret varsa son kaydınızda eksik ya da hatalı bir alan vardır; kaydı açıp
düzeltin. Site, hatalı bir kayıt yüzünden kapanmaz: son çalışan hali yayında kalır.

## Bir yazılımcıya devretmek isterseniz

Sitenin tamamı bu depodadır. İçerik `content/` klasöründe, sayfa iskeleti `build.py` içinde,
tasarım kuralları `DESIGN.md` dosyasında yazar.
