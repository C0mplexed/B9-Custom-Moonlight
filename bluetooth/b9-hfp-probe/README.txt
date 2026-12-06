B9 HFP Probe v0.1.1 — experimentell diagnostik

Den här proben är inte en färdig mikrofonlösning för Moonlight eller Windows.
Den använder befintlig Bluetooth-HAL och öppnar SCO för en vald parkopplad
hörlur. Inget systembibliotek eller fast programvara ändras. Bluetooth och
Magic Remote kopplas från när tjänsten startas om. Fysisk TV-testning av denna
version återstår. Ljudformat och användbart mikrofonljud är inte verifierade.

Bygg på Linux med arm-linux-gnueabi-gcc eller clang + lld:
  sh build.sh
Kompilatorn måste kunna skapa ARMv7 EABI32 soft-float. Kontrollera utskriften
från file och readelf och kör sha256sum libb9hfp.so före överföring. Den här
källkodspaketeringen innehåller inte en färdigbyggd v0.1.1 .so.

För över run-on-tv.sh och det NYBYGGDA libb9hfp.so till /tmp/b9hfp på TV:n.
Katalogen måste ägas av root och ha läge 0700. Källfilerna kan lagras separat;
/tmp försvinner normalt vid omstart. Kör inte en gammal v0.1.0 .so med detta
skript: den saknar manuell start och 30-sekundersinspelning.

På TV:n via SSH, först utan att starta om Bluetooth:
  sh /tmp/b9hfp/run-on-tv.sh --preflight
Kör bara vidare om PREFLIGHT OK visas. Verifiera vid behov ABI utan HFP med
  sh /tmp/b9hfp/run-on-tv.sh --check HEADSET_MAC
Detta startar om Bluetooth och återställer sedan tjänsten.

Aktivt test: använd två SSH-sessioner. I den första, ersätt HEADSET_MAC med
adressen till dina parkopplade lurar och låt kommandot vara igång:
  sh /tmp/b9hfp/run-on-tv.sh --run HEADSET_MAC
När skriptet visar instruktionen, vänta tills Magic Remote fungerar, anslut
headsetet och tryck OK på TV:n. Kör sedan i den andra sessionen:
  touch /tmp/b9hfp/start
Proben väntar upp till 300 s på start efter HAL-kontrollen. Därefter begär den
HFP och SCO, väntar på SCO-callback, stabiliserar i 10 s och spelar in 30 s.
Tiderna kan ändras per körning, hela sekunder 1–3600 utan inledande nollor:
  B9_WAIT_SECONDS=300 B9_STABLE_SECONDS=10 B9_CAPTURE_SECONDS=30 sh /tmp/b9hfp/run-on-tv.sh --run HEADSET_MAC
Inspelning avbryts om SCO-läget ändras, en annan enhets ljud upptäcks, stop
begärs eller 16 MiB nås. Långa inspelningar kan därför avbrytas före tidsgränsen.
Loggens tidsstämplar är Unix-tid enligt TV:ns klocka, inklusive mikrosekunder.

Stoppa från andra sessionen:
  touch /tmp/b9hfp/stop
Skriptet försöker alltid återstarta normaltjänsten utan LD_PRELOAD vid normal
avslutning, timeout och fångade signaler. Om återställningen misslyckas behålls
låset och ett fel visas. Vid strömavbrott, SIGKILL eller processkrasch kan
återställningen inte garanteras. Kontrollera då och återställ manuellt vid behov:
  initctl status webos-bluetooth-service
  initctl stop webos-bluetooth-service
  initctl start webos-bluetooth-service
  initctl status webos-bluetooth-service
Kontrollera att ingen testprocess längre kör innan ett kvarlämnat lås tas bort:
  rmdir /tmp/b9hfp/lock

Resultat: /tmp/b9hfp/probe.log och /tmp/b9hfp/capture.raw. Föregående resultat
flyttas till en previous.*-katalog inför nästa test. Analysera en kopia på
Linux/Windows med python3 analyze.py capture.raw. --pcm-rate 8000 eller 16000
skapar en WAV med en uttryckligen overifierad PCM-tolkning. Dela inte inspelat
ljud om du inte vill; loggar och statistik räcker ofta för diagnostik.

ABI-skyddet från v0.1.0 är kvar: SHA256-kontroll av TV:ns HAL, ELF-laddnings-
områden, 72-byte gränssnitt, 17 funktionspekare, profilpekare, callback-ägare,
rätt tjänst och kontroll att pthread är laddat. Dessa kontroller bevisar inte
att alla leverantörsspecifika callbacks är säkra. Ett låst drivrutinsanrop kan
kräva att tjänsten startas om av övervakaren. Kör inte obevakat eller i produktion.
ABI-underlag: LG B9-disassembly och AOSP bt_hf.h revision 89c7452:
https://android.googlesource.com/platform/hardware/libhardware/+/89c7452/include/hardware/bt_hf.h
